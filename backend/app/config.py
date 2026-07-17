import os
from pydantic_settings import BaseSettings
import dotenv

dotenv.load_dotenv()


class Settings(BaseSettings):
    """
    Central configuration for the Personal Digital Twin backend.
    Values are pulled from environment variables when present, otherwise
    sensible local-dev defaults are used.
    """

    APP_NAME: str = "Personal Digital Twin"
    ENV: str = os.getenv("ENV", "development")

    # --- Database -----------------------------------------------------
    DATABASE_URL: str = os.getenv("DATABASE_URL", "sqlite:///./digital_twin.db")

    # --- Auth -----------------------------------------------------------
    JWT_SECRET: str = os.getenv("JWT_SECRET", "CHANGE_ME_IN_PRODUCTION")
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24  # 24h, fine for a personal tool

    # --- ML ---------------------------------------------------------
    MODEL_DIR: str = os.getenv("MODEL_DIR", "./ml_artifacts")
    MIN_REAL_SAMPLES_TO_RETRAIN: int = int(os.getenv("MIN_REAL_SAMPLES_TO_RETRAIN", "15"))

    # --- RAG / Generative Assistant --------------------------------
    # GEMINI_API_KEY: str = os.getenv("GEMINI_API_KEY", "")
    OPENROUTER_API_KEY: str = os.getenv("OPENROUTER_API_KEY", "")
    OPENROUTER_MODEL: str = os.getenv("OPENROUTER_MODEL", "meta-llama/llama-3.3-70b-instruct")
    CHROMA_DIR: str = os.getenv("CHROMA_DIR", "./chroma_store")

    class Config:
        env_file = ".env"


settings = Settings()
os.makedirs(settings.MODEL_DIR, exist_ok=True)
os.makedirs(settings.CHROMA_DIR, exist_ok=True)
