from typing import List

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session as DBSession

from app.database import get_db
from app.models.db_models import User, CommunicationLog
from app.models.schemas import CommunicationCreate, CommunicationOut
from app.auth.utils import get_current_user
from app.ml import communication_analyzer
from app.rag import vector_store

router = APIRouter(prefix="/api/communication", tags=["communication"])


@router.post("", response_model=CommunicationOut, status_code=201)
def create_log(
    payload: CommunicationCreate,
    db: DBSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    analysis = communication_analyzer.analyze(payload.text)

    entry = CommunicationLog(
        user_id=user.id,
        channel=payload.channel,
        text=payload.text,
        **analysis,
    )
    db.add(entry)
    db.commit()
    db.refresh(entry)

    vector_store.upsert_document(
        user.id, f"comm_{entry.id}",
        f"[{entry.channel} note] {entry.text}",
        {"type": "communication", "date": str(entry.date.date())},
    )

    return entry


@router.get("", response_model=List[CommunicationOut])
def list_logs(db: DBSession = Depends(get_db), user: User = Depends(get_current_user), limit: int = 100):
    return (
        db.query(CommunicationLog)
        .filter(CommunicationLog.user_id == user.id)
        .order_by(CommunicationLog.date.desc())
        .limit(limit)
        .all()
    )


@router.get("/style-profile")
def style_profile(db: DBSession = Depends(get_db), user: User = Depends(get_current_user)):
    logs = (
        db.query(CommunicationLog)
        .filter(CommunicationLog.user_id == user.id)
        .all()
    )
    records = [{
        "sentiment_compound": l.sentiment_compound,
        "formality_score": l.formality_score,
        "avg_sentence_length": l.avg_sentence_length,
        "top_keywords": l.top_keywords,
    } for l in logs]
    return communication_analyzer.summarize_style_over_time(records)
