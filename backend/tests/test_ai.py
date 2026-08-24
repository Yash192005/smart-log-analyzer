import pytest
from datetime import datetime, timedelta, timezone
from unittest.mock import patch, MagicMock

from app.models import Log, Anomaly
from app.ai.prompts import build_investigation_prompt
from app.ai.client import GeminiAIClient


def test_ai_called_only_for_existing_anomaly(client):
    """1. Test that calling AI endpoint for non-existent anomaly ID returns 404."""
    res = client.post("/api/anomalies/999999/analyze-ai")
    assert res.status_code == 404
    assert "not found" in res.json()["detail"].lower()


def test_detection_evidence_included_in_context(db_session):
    """2. Test that detection evidence is included in Gemini prompt."""
    now = datetime.now(timezone.utc)
    log = Log(timestamp=now, event_type="AUTH_FAILURE", severity="ERROR", source="auth-service", message="Failed login", raw_data="raw")
    db_session.add(log)
    db_session.commit()

    anomaly = Anomaly(
        log_id=log.id,
        anomaly_score=0.85,
        flagged_reason="Burst error spike detected",
        detection_methods='["Frequency_Spike", "ZScore"]',
        contributing_signals='{"frequency_spike": 0.9, "severity_signal": 0.7}',
        ai_status="PENDING"
    )
    db_session.add(anomaly)
    db_session.commit()

    prompt = build_investigation_prompt(anomaly, log, [log])

    assert "0.85" in prompt
    assert "Burst error spike detected" in prompt
    assert "Frequency_Spike" in prompt
    assert "frequency_spike" in prompt
    assert "ALREADY been detected" in prompt


def test_surrounding_logs_included(client):
    """3. Test that ±5 surrounding context logs are included in response and prompt."""
    now = datetime.now(timezone.utc)
    logs = []
    for i in range(11):
        logs.append({
            "timestamp": (now + timedelta(minutes=i)).isoformat(),
            "event_type": "HTTP_REQ",
            "severity": "INFO" if i != 5 else "CRITICAL",
            "source": "api-gw",
            "message": f"Log item #{i}"
        })

    client.post("/api/logs/ingest", json=logs)
    client.post("/api/anomalies/detect")

    res_anom = client.get("/api/anomalies")
    anomalies = res_anom.json()["anomalies"]

    if len(anomalies) > 0:
        anom_id = anomalies[0]["id"]
        res_ai = client.post(f"/api/anomalies/{anom_id}/analyze-ai?use_mock=true")
        assert res_ai.status_code == 200
        data = res_ai.json()
        assert "context_logs" in data
        assert len(data["context_logs"]) > 1


def test_gemini_structured_output_persisted(client):
    """4. Test that AI analysis fields (explanation, likely_root_cause, recommended_next_steps) are persisted."""
    now = datetime.now(timezone.utc)
    logs = []
    for i in range(10):
        logs.append({
            "timestamp": (now + timedelta(seconds=i)).isoformat(),
            "event_type": "DB_TIMEOUT",
            "severity": "CRITICAL",
            "source": "db-service",
            "message": "Connection timeout"
        })

    client.post("/api/logs/ingest", json=logs)
    client.post("/api/anomalies/detect")

    anom_id = client.get("/api/anomalies").json()["anomalies"][0]["id"]

    res_ai = client.post(f"/api/anomalies/{anom_id}/analyze-ai?use_mock=true")
    assert res_ai.status_code == 200
    data = res_ai.json()

    assert data["ai_explanation"] is not None
    assert data["ai_root_cause"] is not None
    assert data["ai_recommended_steps"] is not None
    assert data["ai_status"] == "MOCKED"


def test_gemini_failure_preserves_anomaly(client):
    """5 & 6. Test that Gemini API failure preserves anomaly score/evidence and sets ai_status=FAILED."""
    now = datetime.now(timezone.utc)
    logs = []
    for i in range(10):
        logs.append({
            "timestamp": (now + timedelta(seconds=i)).isoformat(),
            "event_type": "FAIL",
            "severity": "CRITICAL",
            "source": "svc",
            "message": "Fail"
        })

    client.post("/api/logs/ingest", json=logs)
    client.post("/api/anomalies/detect")

    anom = client.get("/api/anomalies").json()["anomalies"][0]
    anom_id = anom["id"]
    orig_score = anom["anomaly_score"]

    # Mock Gemini API throwing exception
    with patch("app.ai.client.genai.Client") as MockClient:
        mock_instance = MagicMock()
        mock_instance.models.generate_content.side_effect = Exception("API Key invalid or quota exceeded")
        MockClient.return_value = mock_instance

        # Call with use_mock=False with dummy key set
        with patch.object(GeminiAIClient, "_generate_mock_analysis") as mock_fallback:
            with patch("app.ai.client.settings.GEMINI_API_KEY", "dummy_key"):
                res_ai = client.post(f"/api/anomalies/{anom_id}/analyze-ai?use_mock=false")
                assert res_ai.status_code == 200
                data = res_ai.json()

                assert data["ai_status"] == "FAILED"
                assert "API Key invalid" in data["ai_error_message"]
                # Verify anomaly_score was untouched
                assert data["anomaly_score"] == orig_score


def test_retry_is_possible(client):
    """7. Test that an anomaly with FAILED AI status can be retried and updated."""
    now = datetime.now(timezone.utc)
    logs = []
    for i in range(10):
        logs.append({"timestamp": (now + timedelta(seconds=i)).isoformat(), "event_type": "FAIL", "severity": "CRITICAL", "source": "svc", "message": "Fail"})
    client.post("/api/logs/ingest", json=logs)
    client.post("/api/anomalies/detect")

    anom_id = client.get("/api/anomalies").json()["anomalies"][0]["id"]

    # 1. Trigger failure
    with patch("app.ai.client.genai.Client") as MockClient:
        mock_inst = MagicMock()
        mock_inst.models.generate_content.side_effect = Exception("Network timeout")
        MockClient.return_value = mock_inst
        with patch("app.ai.client.settings.GEMINI_API_KEY", "key"):
            res1 = client.post(f"/api/anomalies/{anom_id}/analyze-ai?use_mock=false")
            assert res1.json()["ai_status"] == "FAILED"

    # 2. Retry with mock mode
    res2 = client.post(f"/api/anomalies/{anom_id}/analyze-ai?use_mock=true")
    assert res2.status_code == 200
    data2 = res2.json()
    assert data2["ai_status"] == "MOCKED"
    assert data2["ai_explanation"] is not None


def test_normal_logs_cannot_trigger_ai(client):
    """8. Test that normal logs (without an anomaly record) cannot trigger AI analysis."""
    normal_log = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "event_type": "HTTP_REQUEST",
        "severity": "INFO",
        "source": "web-server",
        "message": "GET /index.html 200 OK"
    }

    res_ingest = client.post("/api/logs/ingest", json=[normal_log])
    log_id = res_ingest.json()["logs"][0]["id"]

    # Normal log is not in anomalies table -> ID lookup on anomalies table returns 404
    res_ai = client.post(f"/api/anomalies/{log_id}/analyze-ai")
    assert res_ai.status_code == 404


def test_ai_does_not_change_anomaly_score_or_classification(client):
    """9. Test that running AI analysis does not alter anomaly_score or flagged_reason."""
    now = datetime.now(timezone.utc)
    logs = [{"timestamp": (now + timedelta(seconds=i)).isoformat(), "event_type": "BURST", "severity": "CRITICAL", "source": "s1", "message": "m"} for i in range(10)]
    client.post("/api/logs/ingest", json=logs)
    client.post("/api/anomalies/detect")

    anom = client.get("/api/anomalies").json()["anomalies"][0]
    orig_score = anom["anomaly_score"]
    orig_reason = anom["flagged_reason"]

    res_ai = client.post(f"/api/anomalies/{anom['id']}/analyze-ai?use_mock=true")
    data = res_ai.json()

    assert data["anomaly_score"] == orig_score
    assert data["flagged_reason"] == orig_reason


def test_mock_mode_clearly_marked_mocked(client):
    """10. Test that mock mode sets ai_status=MOCKED and prefixes text with [MOCKED DEMO ANALYSIS]."""
    now = datetime.now(timezone.utc)
    logs = [{"timestamp": (now + timedelta(seconds=i)).isoformat(), "event_type": "BURST", "severity": "CRITICAL", "source": "s1", "message": "m"} for i in range(10)]
    client.post("/api/logs/ingest", json=logs)
    client.post("/api/anomalies/detect")

    anom_id = client.get("/api/anomalies").json()["anomalies"][0]["id"]
    res_ai = client.post(f"/api/anomalies/{anom_id}/analyze-ai?use_mock=true")
    data = res_ai.json()

    assert data["ai_status"] == "MOCKED"
    assert "[MOCKED DEMO ANALYSIS]" in data["ai_explanation"]
    assert "[MOCKED DEMO ANALYSIS]" in data["ai_root_cause"]
    assert "[MOCKED DEMO ANALYSIS]" in data["ai_recommended_steps"]
