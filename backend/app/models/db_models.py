from sqlalchemy import (
    Column, Integer, String, Float, DateTime, ForeignKey, Text, Boolean
)
from sqlalchemy.orm import relationship
from datetime import datetime
from app.database import Base


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    email = Column(String, unique=True, index=True, nullable=False)
    hashed_password = Column(String, nullable=False)
    full_name = Column(String, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    sessions = relationship("WorkSession", back_populates="owner", cascade="all, delete-orphan")
    comm_logs = relationship("CommunicationLog", back_populates="owner", cascade="all, delete-orphan")
    predictions = relationship("Prediction", back_populates="owner", cascade="all, delete-orphan")


class WorkSession(Base):
    """
    A single manually-logged unit of work. This is the core behavioral
    signal the Digital Twin learns from — deliberately simple to fill in
    (takes <30s) so real data actually accumulates.
    """
    __tablename__ = "work_sessions"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)

    date = Column(DateTime, default=datetime.utcnow, index=True)
    start_hour = Column(Float, nullable=False)       # e.g. 9.5 = 9:30am
    duration_hours = Column(Float, nullable=False)
    task_category = Column(String, nullable=False)   # coding / meetings / learning / writing / admin
    planned_tasks = Column(Integer, default=0)
    completed_tasks = Column(Integer, default=0)
    self_reported_focus = Column(Integer, nullable=False)   # 1-10
    interruptions = Column(Integer, default=0)
    mood = Column(Integer, nullable=True)             # 1-10, optional
    notes = Column(Text, nullable=True)

    # Label used for supervised training: the user's own end-of-session
    # productivity rating. This is what productivity_model.py predicts.
    productivity_score = Column(Float, nullable=False)  # 0-100

    owner = relationship("User", back_populates="sessions")


class CommunicationLog(Base):
    """
    Free-text the user pastes in (an email draft, a Slack message, notes)
    for style / sentiment / topic analysis. Nothing is scraped or
    auto-collected — the user chooses what to log.
    """
    __tablename__ = "communication_logs"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)

    date = Column(DateTime, default=datetime.utcnow)
    channel = Column(String, default="note")  # email / chat / note / doc
    text = Column(Text, nullable=False)

    sentiment_compound = Column(Float, nullable=True)
    sentiment_label = Column(String, nullable=True)
    avg_sentence_length = Column(Float, nullable=True)
    formality_score = Column(Float, nullable=True)
    top_keywords = Column(String, nullable=True)  # comma-separated

    owner = relationship("User", back_populates="comm_logs")


class Prediction(Base):
    """
    A stored snapshot of a model prediction, so the Explainable AI
    dashboard can show historical predictions vs. what actually happened.
    """
    __tablename__ = "predictions"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)

    predicted_score = Column(Float, nullable=False)
    confidence = Column(Float, nullable=False)
    model_version = Column(String, nullable=False)
    top_features_json = Column(Text, nullable=False)  # SHAP feature importances, JSON string

    owner = relationship("User", back_populates="predictions")


class Recommendation(Base):
    __tablename__ = "recommendations"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)

    category = Column(String, nullable=False)   # timing / learning / break / prioritization
    text = Column(Text, nullable=False)
    reason = Column(Text, nullable=False)
    accepted = Column(Boolean, nullable=True)  # user feedback, for future personalization
