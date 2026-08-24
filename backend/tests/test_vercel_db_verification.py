import os
import pytest
from fastapi.testclient import TestClient
from app.main import app
from app.config import get_default_database_url

def test_app_starts_successfully(client):
    """1. Verify application health check endpoint starts successfully."""
    response = client.get("/")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "healthy"


def test_generate_sample_succeeds(client):
    """2. Verify POST /api/logs/generate-sample succeeds and ingests logs."""
    response = client.post("/api/logs/generate-sample")
    assert response.status_code == 200
    data = response.json()
    assert data["ingested_count"] > 0
    assert data["total_received"] > 0


def test_get_logs_returns_generated_logs(client):
    """3. Verify GET /api/logs returns generated logs."""
    client.post("/api/logs/generate-sample")
    response = client.get("/api/logs")
    assert response.status_code == 200
    data = response.json()
    assert data["total"] > 0
    assert len(data["logs"]) > 0


def test_detect_anomalies_succeeds(client):
    """4. Verify POST /api/anomalies/detect succeeds."""
    client.post("/api/logs/generate-sample")
    response = client.post("/api/anomalies/detect?force_rescan=true")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "success"
    assert data["anomalies_detected"] > 0


def test_get_anomalies_returns_detected(client):
    """5. Verify GET /api/anomalies returns detected anomalies."""
    client.post("/api/logs/generate-sample")
    client.post("/api/anomalies/detect?force_rescan=true")
    response = client.get("/api/anomalies")
    assert response.status_code == 200
    data = response.json()
    assert data["total"] > 0
    assert len(data["anomalies"]) > 0


def test_local_dev_uses_relative_sqlite_path(monkeypatch):
    """6. Verify local development defaults to ./logs.db when VERCEL is not set."""
    monkeypatch.delenv("VERCEL", raising=False)
    monkeypatch.delenv("VERCEL_ENV", raising=False)
    monkeypatch.delenv("AWS_LAMBDA_FUNCTION_NAME", raising=False)
    monkeypatch.delenv("DATABASE_URL", raising=False)
    
    url = get_default_database_url()
    assert url == "sqlite:///./logs.db"


def test_vercel_environment_uses_tmp_sqlite_path(monkeypatch):
    """7. Verify Vercel environment uses /tmp/logs.db when VERCEL=1."""
    monkeypatch.setenv("VERCEL", "1")
    monkeypatch.delenv("DATABASE_URL", raising=False)
    
    url = get_default_database_url()
    assert url == "sqlite:////tmp/logs.db"
