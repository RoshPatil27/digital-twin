from fastapi import APIRouter, Depends

from app.models.db_models import User
from app.models.schemas import AssistantQuery
from app.auth.utils import get_current_user
from app.rag import assistant

router = APIRouter(prefix="/api/assistant", tags=["assistant"])


@router.post("/ask")
def ask(payload: AssistantQuery, user: User = Depends(get_current_user)):
    answer = assistant.ask(user.id, payload.question)
    return {"answer": answer}
