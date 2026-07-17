from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.database import Base, engine
from app.config import settings
from app.auth.routes import router as auth_router
from app.routers.sessions import router as sessions_router
from app.routers.predictions import router as predictions_router
from app.routers.communication import router as communication_router
from app.routers.recommendations import router as recommendations_router
from app.routers.assistant import router as assistant_router
from app.routers.dashboard import router as dashboard_router

# Import model modules so their tables register with Base.metadata
from app.models import db_models  # noqa: F401

Base.metadata.create_all(bind=engine)

app = FastAPI(
    title=settings.APP_NAME,
    description="AI-powered personal digital twin: work habits, productivity prediction, "
                 "communication style analysis, recommendations, and a RAG assistant.",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # tighten to your frontend origin in production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth_router)
app.include_router(sessions_router)
app.include_router(predictions_router)
app.include_router(communication_router)
app.include_router(recommendations_router)
app.include_router(assistant_router)
app.include_router(dashboard_router)


@app.get("/api/health")
def health():
    return {"status": "ok", "app": settings.APP_NAME}
