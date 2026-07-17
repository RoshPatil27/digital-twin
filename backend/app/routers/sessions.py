from datetime import datetime
from typing import List

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session as DBSession

from app.database import get_db
from app.models.db_models import User, WorkSession
from app.models.schemas import WorkSessionCreate, WorkSessionOut
from app.auth.utils import get_current_user
from app.rag import vector_store

router = APIRouter(prefix="/api/sessions", tags=["sessions"])


@router.post("", response_model=WorkSessionOut, status_code=201)
def create_session(
    payload: WorkSessionCreate,
    db: DBSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    entry = WorkSession(user_id=user.id, date=payload.date or datetime.utcnow(), **payload.dict(exclude={"date"}))
    db.add(entry)
    db.commit()
    db.refresh(entry)

    # Index into the personal knowledge base for the RAG assistant
    text = (
        f"On {entry.date.date()}, worked {entry.duration_hours}h on {entry.task_category} "
        f"starting at {entry.start_hour}:00. Completed {entry.completed_tasks}/{entry.planned_tasks} "
        f"planned tasks, focus {entry.self_reported_focus}/10, {entry.interruptions} interruptions, "
        f"self-rated productivity {entry.productivity_score}/100."
        + (f" Notes: {entry.notes}" if entry.notes else "")
    )
    vector_store.upsert_document(
        user.id, f"session_{entry.id}", text,
        {"type": "work_session", "date": str(entry.date.date())}
    )

    return entry


@router.get("", response_model=List[WorkSessionOut])
def list_sessions(
    db: DBSession = Depends(get_db),
    user: User = Depends(get_current_user),
    limit: int = 200,
):
    return (
        db.query(WorkSession)
        .filter(WorkSession.user_id == user.id)
        .order_by(WorkSession.date.desc())
        .limit(limit)
        .all()
    )


@router.delete("/{session_id}", status_code=204)
def delete_session(session_id: int, db: DBSession = Depends(get_db), user: User = Depends(get_current_user)):
    db.query(WorkSession).filter(WorkSession.id == session_id, WorkSession.user_id == user.id).delete()
    db.commit()
    return None
