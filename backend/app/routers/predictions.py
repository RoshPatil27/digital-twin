import json
from datetime import datetime
from typing import List, Optional

import pandas as pd
from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session as DBSession

from app.database import get_db
from app.models.db_models import User, WorkSession, Prediction
from app.models.schemas import PredictionOut
from app.auth.utils import get_current_user
from app.ml import productivity_model
from app.config import settings

router = APIRouter(prefix="/api/predictions", tags=["predictions"])


class PredictionRequest(BaseModel):
    start_hour: float = Field(ge=0, le=24)
    duration_hours: float = Field(gt=0, le=16)
    task_category: str
    planned_tasks: int = 3
    self_reported_focus: int = Field(default=6, ge=1, le=10)
    interruptions: int = 2
    mood: int = Field(default=6, ge=1, le=10)
    date: Optional[datetime] = None


def _to_features(req: PredictionRequest) -> dict:
    d = req.date or datetime.utcnow()
    return {
        "start_hour": req.start_hour,
        "duration_hours": req.duration_hours,
        "planned_tasks": req.planned_tasks,
        "completed_tasks": req.planned_tasks,  # assume best case for a "planned" prediction
        "self_reported_focus": req.self_reported_focus,
        "interruptions": req.interruptions,
        "mood": req.mood,
        "day_of_week": d.weekday(),
        "is_weekend": int(d.weekday() >= 5),
        "task_category": req.task_category,
    }


@router.post("/predict", response_model=PredictionOut)
def predict(
    payload: PredictionRequest,
    db: DBSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    features = _to_features(payload)
    score, confidence, version, top_features = productivity_model.predict_with_explanation(features)

    record = Prediction(
        user_id=user.id,
        predicted_score=score,
        confidence=confidence,
        model_version=version,
        top_features_json=json.dumps(top_features),
    )
    db.add(record)
    db.commit()

    return PredictionOut(
        predicted_score=round(score, 1),
        confidence=round(confidence, 2),
        model_version=version,
        top_features=top_features,
    )


@router.post("/retrain")
def retrain(db: DBSession = Depends(get_db), user: User = Depends(get_current_user)):
    real_sessions = db.query(WorkSession).filter(WorkSession.user_id == user.id).all()

    if len(real_sessions) < settings.MIN_REAL_SAMPLES_TO_RETRAIN:
        df = None
        note = (
            f"Only {len(real_sessions)} real sessions logged "
            f"(need {settings.MIN_REAL_SAMPLES_TO_RETRAIN}+ for the model to lean on real data) — "
            f"retrained on the bootstrap dataset only."
        )
    else:
        df = pd.DataFrame([{
            "start_hour": s.start_hour, "duration_hours": s.duration_hours,
            "planned_tasks": s.planned_tasks, "completed_tasks": s.completed_tasks,
            "self_reported_focus": s.self_reported_focus, "interruptions": s.interruptions,
            "mood": s.mood or 6, "date": s.date, "task_category": s.task_category,
            "productivity_score": s.productivity_score,
        } for s in real_sessions])
        note = f"Retrained using {len(real_sessions)} real logged sessions."

    result = productivity_model.train(df)
    return {
        "model_version": result.model_version,
        "n_samples": result.n_samples,
        "used_real_data": result.used_real_data,
        "cross_validation_metrics": result.metrics,
        "note": note,
    }


@router.get("/metrics")
def metrics():
    return productivity_model.get_stored_metrics()


@router.get("/history")
def history(db: DBSession = Depends(get_db), user: User = Depends(get_current_user), limit: int = 50) -> List[dict]:
    rows = (
        db.query(Prediction)
        .filter(Prediction.user_id == user.id)
        .order_by(Prediction.created_at.desc())
        .limit(limit)
        .all()
    )
    return [{
        "id": r.id,
        "created_at": r.created_at.isoformat(),
        "predicted_score": r.predicted_score,
        "confidence": r.confidence,
        "model_version": r.model_version,
        "top_features": json.loads(r.top_features_json),
    } for r in rows]
