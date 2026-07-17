from datetime import datetime
from typing import Optional, List


# ---------- Auth ----------
from pydantic import BaseModel, EmailStr, field_validator, Field

class UserCreate(BaseModel):
    email: EmailStr
    password: str
    full_name: str

    @field_validator("password")
    @classmethod
    def validate_password(cls, v):
        if len(v.encode("utf-8")) > 72:
            raise ValueError("Password must be 72 bytes or fewer")
        return v


class UserLogin(BaseModel):
    email: EmailStr
    password: str


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"


class UserOut(BaseModel):
    id: int
    email: EmailStr
    full_name: Optional[str]

    class Config:
        from_attributes = True


# ---------- Work Sessions ----------
class WorkSessionCreate(BaseModel):
    date: Optional[datetime] = None
    start_hour: float = Field(ge=0, le=24)
    duration_hours: float = Field(gt=0, le=16)
    task_category: str
    planned_tasks: int = 0
    completed_tasks: int = 0
    self_reported_focus: int = Field(ge=1, le=10)
    interruptions: int = 0
    mood: Optional[int] = Field(default=None, ge=1, le=10)
    notes: Optional[str] = None
    productivity_score: float = Field(ge=0, le=100)


class WorkSessionOut(WorkSessionCreate):
    id: int

    class Config:
        from_attributes = True


# ---------- Communication ----------
class CommunicationCreate(BaseModel):
    channel: str = "note"
    text: str = Field(min_length=1)


class CommunicationOut(BaseModel):
    id: int
    date: datetime
    channel: str
    text: str
    sentiment_compound: Optional[float]
    sentiment_label: Optional[str]
    avg_sentence_length: Optional[float]
    formality_score: Optional[float]
    top_keywords: Optional[str]

    class Config:
        from_attributes = True


# ---------- Predictions ----------
class PredictionOut(BaseModel):
    predicted_score: float
    confidence: float
    model_version: str
    top_features: List[dict]


# ---------- Recommendations ----------
class RecommendationOut(BaseModel):
    id: int
    category: str
    text: str
    reason: str
    accepted: Optional[bool]

    class Config:
        from_attributes = True


class AssistantQuery(BaseModel):
    question: str
