import os

def get_default_database_url() -> str:
    """
    Returns default SQLite database URL.
    Uses /tmp/logs.db in Vercel/Serverless read-only environments,
    and ./logs.db for standard local development.
    """
    if os.getenv("DATABASE_URL"):
        return os.environ["DATABASE_URL"]
    
    # Check if running in Vercel or AWS Lambda serverless runtime
    if os.getenv("VERCEL") or os.getenv("AWS_LAMBDA_FUNCTION_NAME") or os.getenv("VERCEL_ENV"):
        return "sqlite:////tmp/logs.db"
    
    return "sqlite:///./logs.db"


class Settings:
    PROJECT_NAME: str = "Smart Log Analyzer & Anomaly Detector"
    DATABASE_URL: str = get_default_database_url()
    GEMINI_API_KEY: str = os.getenv("GEMINI_API_KEY", "")
    DEFAULT_PAGE_SIZE: int = 50


settings = Settings()
