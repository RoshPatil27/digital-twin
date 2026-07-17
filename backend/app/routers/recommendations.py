import pandas as pd
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session as DBSession

from app.database import get_db
from app.models.db_models import User, WorkSession, Recommendation
from app.models.schemas import RecommendationOut
from app.auth.utils import get_current_user
from app.ml import recommender

router = APIRouter(prefix="/api/recommendations", tags=["recommendations"])


@router.get("/generate", response_model=list[RecommendationOut])
def generate(db: DBSession = Depends(get_db), user: User = Depends(get_current_user)):
    sessions = db.query(WorkSession).filter(WorkSession.user_id == user.id).all()
    df = pd.DataFrame([{
        "start_hour": s.start_hour, "task_category": s.task_category,
        "planned_tasks": s.planned_tasks, "completed_tasks": s.completed_tasks,
        "interruptions": s.interruptions, "productivity_score": s.productivity_score,
    } for s in sessions])

    generated = recommender.generate_recommendations(df)

    saved = []
    for rec in generated:
        entry = Recommendation(user_id=user.id, **rec)
        db.add(entry)
        db.flush()
        saved.append(entry)
    db.commit()
    for s in saved:
        db.refresh(s)

    return saved


@router.post("/{rec_id}/feedback")
def feedback(rec_id: int, accepted: bool, db: DBSession = Depends(get_db), user: User = Depends(get_current_user)):
    rec = db.query(Recommendation).filter(Recommendation.id == rec_id, Recommendation.user_id == user.id).first()
    if rec:
        rec.accepted = accepted
        db.commit()
    return {"ok": True}
