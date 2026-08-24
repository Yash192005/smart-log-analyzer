import os
from pydantic_settings import BaseSettings

class Settings:
    PROJECT_NAME: str = "Smart Log Analyzer & Anomaly Detector"
    DATABASE_URL: str = os.getenv("DATABASE_URL", "sqlite:///./logs.db")
    GEMINI_API_KEY: str = os.getenv("GEMINI_API_KEY", "")
    DEFAULT_PAGE_SIZE: int = 50

settings = Settings()
