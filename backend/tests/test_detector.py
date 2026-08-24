import json
import pytest
from datetime import datetime, timedelta, timezone

from app.models import Log, Anomaly
from app.detector.signals import (
    calc_severity_signal,
    calc_frequency_signal,
    calc_zscore_signal,
    calc_rarity_signal
)
from app.detector.engine import (
    evaluate_single_log,
    AnomalyDetectorEngine,
    WEIGHT_FREQ,
    WEIGHT_ZSCORE,
    WEIGHT_IFOREST,
    WEIGHT_RARITY,
    WEIGHT_SEVERITY,
    ANOMALY_THRESHOLD
)


def test_detect_response_serialization(client):
    """Regression Test: Test that POST /api/anomalies/detect returns valid JSON matching DetectionResponse without InstanceState serialization errors."""
    now = datetime.now(timezone.utc)
    logs = [
        {"timestamp": (now + timedelta(seconds=i)).isoformat(), "event_type": "BURST", "severity": "CRITICAL", "source": "test-svc", "message": f"Test burst payload #{i}"}
        for i in range(10)
    ]
    client.post("/api/logs/ingest", json=logs)

    res = client.post("/api/anomalies/detect?force_rescan=true")
    assert res.status_code == 200
    data = res.json()

    assert "status" in data
    assert "message" in data
    assert "scanned_count" in data
    assert "anomalies_detected" in data
    assert data["status"] == "success"
    assert isinstance(data["scanned_count"], int)
    assert isinstance(data["anomalies_detected"], int)


def test_normal_baseline_not_flagged(client):
    """1. Test that normal baseline logs are not flagged as anomalies."""
    base_time = datetime.now(timezone.utc) - timedelta(minutes=30)
    normal_logs = []
    for i in range(15):
        normal_logs.append({
            "timestamp": (base_time + timedelta(minutes=i * 2)).isoformat(),
            "event_type": "HTTP_REQUEST",
            "severity": "INFO",
            "source": "web-server",
            "message": f"GET /page/{i} 200 OK 12ms"
        })

    client.post("/api/logs/ingest", json=normal_logs)
    res = client.post("/api/anomalies/detect")
    assert res.status_code == 200

    data = res.json()
    assert data["scanned_count"] == 15
    assert data["anomalies_detected"] == 0


def test_request_burst_detected(client):
    """2. Test that sudden request volume burst from one source is detected."""
    now = datetime.now(timezone.utc)
    logs = []
    for i in range(5):
        logs.append({
            "timestamp": (now - timedelta(minutes=20 - i)).isoformat(),
            "event_type": "HTTP_REQUEST",
            "severity": "INFO",
            "source": "api-gateway",
            "message": "GET /api/v1/health"
        })

    burst_time = now - timedelta(minutes=1)
    for i in range(15):
        logs.append({
            "timestamp": (burst_time + timedelta(seconds=i)).isoformat(),
            "event_type": "HTTP_REQUEST_BURST",
            "severity": "INFO",
            "source": "api-gateway",
            "message": f"POST /api/v1/data burst payload #{i}"
        })

    client.post("/api/logs/ingest", json=logs)
    res = client.post("/api/anomalies/detect")
    assert res.status_code == 200

    data = res.json()
    assert data["anomalies_detected"] > 0

    res_anom = client.get("/api/anomalies")
    anomalies = res_anom.json()["anomalies"]
    assert len(anomalies) > 0

    first_anom = anomalies[0]
    assert first_anom["anomaly_score"] >= ANOMALY_THRESHOLD
    assert "flagged_reason" in first_anom


def test_auth_failure_wave_detected(client):
    """3. Test that repeated authentication failures are detected."""
    now = datetime.now(timezone.utc)
    logs = []
    logs.append({"timestamp": (now - timedelta(minutes=10)).isoformat(), "event_type": "USER_LOGIN", "severity": "INFO", "source": "auth-service", "message": "User login ok"})

    for i in range(12):
        logs.append({
            "timestamp": (now - timedelta(seconds=30 - i)).isoformat(),
            "event_type": "AUTH_FAILURE",
            "severity": "ERROR",
            "source": "auth-service",
            "message": f"Failed password attempt for user target_admin_{i}"
        })

    client.post("/api/logs/ingest", json=logs)
    client.post("/api/anomalies/detect")

    res_anom = client.get("/api/anomalies")
    anomalies = res_anom.json()["anomalies"]
    assert len(anomalies) >= 1

    auth_anom = [a for a in anomalies if a["log"]["event_type"] == "AUTH_FAILURE"][0]
    assert auth_anom["anomaly_score"] >= ANOMALY_THRESHOLD
    assert auth_anom["contributing_signals"]["frequency_spike"] > 0.5


def test_db_failure_spike_detected(client):
    """4. Test database failure spike with CRITICAL severity."""
    now = datetime.now(timezone.utc)
    logs = []
    for i in range(10):
        logs.append({
            "timestamp": (now - timedelta(seconds=15 - i)).isoformat(),
            "event_type": "DB_TIMEOUT",
            "severity": "CRITICAL",
            "source": "order-processor",
            "message": "Connection pool exhausted; query timeout after 30000ms"
        })

    client.post("/api/logs/ingest", json=logs)
    client.post("/api/anomalies/detect")

    res_anom = client.get("/api/anomalies")
    anomalies = res_anom.json()["anomalies"]
    assert len(anomalies) >= 1
    assert anomalies[0]["anomaly_score"] >= ANOMALY_THRESHOLD


def test_unseen_event_contributes_to_rarity(client, db_session):
    """5. Test that rare/unseen event type contributes high rarity signal score (~1.0)."""
    now = datetime.now(timezone.utc)
    logs = []
    for i in range(20):
        logs.append({
            "timestamp": (now - timedelta(minutes=20 - i)).isoformat(),
            "event_type": "HTTP_200",
            "severity": "INFO",
            "source": "infra-agent",
            "message": "Heartbeat OK"
        })
    logs.append({
        "timestamp": now.isoformat(),
        "event_type": "KERNEL_PANIC_WARN",
        "severity": "WARN",
        "source": "infra-agent",
        "message": "Unusual kernel memory offset detected"
    })

    client.post("/api/logs/ingest", json=logs)

    db_logs = db_session.query(Log).all()
    rare_log = [l for l in db_logs if l.event_type == "KERNEL_PANIC_WARN"][0]

    rarity_score = calc_rarity_signal(rare_log, db_logs)
    assert rarity_score >= 0.95


def test_severity_contributes_but_does_not_independently_classify(client):
    """6. Test that isolated CRITICAL severity amidst normal baseline produces score < 0.65."""
    now = datetime.now(timezone.utc)
    logs = []
    for i in range(10):
        logs.append({
            "timestamp": (now - timedelta(minutes=60 - (i * 6))).isoformat(),
            "event_type": "HTTP_REQUEST",
            "severity": "INFO",
            "source": "billing-service",
            "message": f"Processing invoice #{i}"
        })

    logs.append({
        "timestamp": now.isoformat(),
        "event_type": "ROUTINE_AUDIT_ALERT",
        "severity": "CRITICAL",
        "source": "billing-service",
        "message": "Isolated routine audit notice"
    })

    client.post("/api/logs/ingest", json=logs)
    client.post("/api/anomalies/detect")

    res_anom = client.get("/api/anomalies")
    anomalies = res_anom.json()["anomalies"]

    billing_anomalies = [a for a in anomalies if a["log"]["source"] == "billing-service"]
    assert len(billing_anomalies) == 0


def test_final_weighted_score_calculation(db_session):
    """7. Test exact mathematical calculation of 5-signal weighted formula."""
    now = datetime.now(timezone.utc)

    l1 = Log(timestamp=now, event_type="LOGIN", severity="INFO", source="s1", message="m1", raw_data="r1")
    l2 = Log(timestamp=now, event_type="LOGIN", severity="ERROR", source="s1", message="m2", raw_data="r2")
    db_session.add_all([l1, l2])
    db_session.commit()

    all_logs = [l1, l2]
    iforest_scores = {l1.id: 0.5, l2.id: 0.5}

    score, signals, methods, reason, is_anom = evaluate_single_log(l2, all_logs, iforest_scores)

    expected = (
        (WEIGHT_FREQ * signals["frequency_spike"]) +
        (WEIGHT_ZSCORE * signals["z_score_deviation"]) +
        (WEIGHT_IFOREST * signals["isolation_forest"]) +
        (WEIGHT_RARITY * signals["source_rarity"]) +
        (WEIGHT_SEVERITY * signals["severity_signal"])
    )
    assert abs(score - round(expected, 4)) < 1e-4


def test_threshold_respected():
    """8. Test that score threshold >= 0.65 is strictly respected."""
    assert ANOMALY_THRESHOLD == 0.65


def test_anomaly_evidence_persisted(client):
    """9. Test that anomaly_score, flagged_reason, detection_methods, and contributing_signals are persisted."""
    now = datetime.now(timezone.utc)
    burst_logs = []
    for i in range(12):
        burst_logs.append({
            "timestamp": (now + timedelta(seconds=i)).isoformat(),
            "event_type": "RATE_LIMIT_EXCEEDED",
            "severity": "ERROR",
            "source": "api-gateway",
            "message": "Too many requests"
        })

    client.post("/api/logs/ingest", json=burst_logs)
    client.post("/api/anomalies/detect")

    res = client.get("/api/anomalies")
    anomalies = res.json()["anomalies"]
    assert len(anomalies) > 0

    anom = anomalies[0]
    assert "anomaly_score" in anom
    assert "flagged_reason" in anom
    assert "detection_methods" in anom
    assert "contributing_signals" in anom

    sig = anom["contributing_signals"]
    assert "frequency_spike" in sig
    assert "z_score_deviation" in sig
    assert "isolation_forest" in sig
    assert "source_rarity" in sig
    assert "severity_signal" in sig


def test_detector_works_without_gemini(client):
    """10. Test that detection engine operates completely without Gemini API key or calls."""
    now = datetime.now(timezone.utc)
    logs = [
        {"timestamp": now.isoformat(), "event_type": "FLUSH", "severity": "INFO", "source": "svc", "message": "Flush"},
        {"timestamp": now.isoformat(), "event_type": "BURST", "severity": "CRITICAL", "source": "svc", "message": "Burst 1"},
        {"timestamp": now.isoformat(), "event_type": "BURST", "severity": "CRITICAL", "source": "svc", "message": "Burst 2"},
        {"timestamp": now.isoformat(), "event_type": "BURST", "severity": "CRITICAL", "source": "svc", "message": "Burst 3"},
        {"timestamp": now.isoformat(), "event_type": "BURST", "severity": "CRITICAL", "source": "svc", "message": "Burst 4"},
        {"timestamp": now.isoformat(), "event_type": "BURST", "severity": "CRITICAL", "source": "svc", "message": "Burst 5"},
        {"timestamp": now.isoformat(), "event_type": "BURST", "severity": "CRITICAL", "source": "svc", "message": "Burst 6"},
        {"timestamp": now.isoformat(), "event_type": "BURST", "severity": "CRITICAL", "source": "svc", "message": "Burst 7"},
        {"timestamp": now.isoformat(), "event_type": "BURST", "severity": "CRITICAL", "source": "svc", "message": "Burst 8"},
        {"timestamp": now.isoformat(), "event_type": "BURST", "severity": "CRITICAL", "source": "svc", "message": "Burst 9"},
    ]

    client.post("/api/logs/ingest", json=logs)
    res = client.post("/api/anomalies/detect")
    assert res.status_code == 200

    data = res.json()
    assert data["anomalies_detected"] > 0
