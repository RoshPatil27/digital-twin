import pandas as pd
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session as DBSession

from app.database import get_db
from app.models.db_models import User, WorkSession
from app.auth.utils import get_current_user

router = APIRouter(prefix="/api/dashboard", tags=["dashboard"])


@router.get("/profile")
def profile(db: DBSession = Depends(get_db), user: User = Depends(get_current_user)):
    sessions = db.query(WorkSession).filter(WorkSession.user_id == user.id).all()
    if not sessions:
        return {"has_data": False}

    df = pd.DataFrame([{
        "date": s.date, "start_hour": s.start_hour, "duration_hours": s.duration_hours,
        "task_category": s.task_category, "self_reported_focus": s.self_reported_focus,
        "interruptions": s.interruptions, "productivity_score": s.productivity_score,
        "planned_tasks": s.planned_tasks, "completed_tasks": s.completed_tasks,
    } for s in sessions])

    top_category = df["task_category"].value_counts().idxmax()
    avg_start = round(float(df["start_hour"].mean()), 1)
    avg_duration = round(float(df["duration_hours"].mean()), 1)
    avg_focus = round(float(df["self_reported_focus"].mean()), 1)
    avg_score = round(float(df["productivity_score"].mean()), 1)
    completion_rate = round(
        float((df["completed_tasks"].sum() / max(df["planned_tasks"].sum(), 1)) * 100), 1
    )

    trend = (
        df.sort_values("date")
        .assign(date=lambda d: d["date"].dt.strftime("%Y-%m-%d"))
        [["date", "productivity_score"]]
        .to_dict(orient="records")
    )

    heatmap = (
        df.assign(hour_bucket=(df["start_hour"] // 2 * 2).astype(int))
        .groupby("hour_bucket")["productivity_score"].mean()
        .round(1).to_dict()
    )

    return {
        "has_data": True,
        "n_sessions": len(df),
        "preferred_task_category": top_category,
        "avg_start_hour": avg_start,
        "avg_session_duration": avg_duration,
        "avg_focus": avg_focus,
        "avg_productivity_score": avg_score,
        "task_completion_rate": completion_rate,
        "productivity_trend": trend,
        "focus_heatmap_by_hour": heatmap,
    }
