import pytest
import io
from datetime import datetime, timezone, timedelta

def test_valid_log_ingestion(client):
    """Test ingestion of a fully valid log record."""
    valid_payload = {
        "timestamp": "2026-08-24T10:00:00Z",
        "event_type": "HTTP_REQUEST",
        "severity": "INFO",
        "source": "api-gateway",
        "message": "GET /api/v1/users 200 OK 45ms"
    }

    response = client.post("/api/logs/ingest", json=[valid_payload])
    assert response.status_code == 200
    data = response.json()

    assert data["total_received"] == 1
    assert data["ingested_count"] == 1
    assert data["malformed_count"] == 0
    assert len(data["logs"]) == 1

    log = data["logs"][0]
    assert log["severity"] == "INFO"
    assert log["source"] == "api-gateway"
    assert log["event_type"] == "HTTP_REQUEST"
    assert log["is_malformed"] is False
    assert log["timestamp_provenance"] == "ORIGINAL"
    assert "2026-08-24" in log["timestamp"]
    assert log["raw_data"] is not None


def test_missing_timestamp_handling(client):
    """Test missing timestamp handling: raw_data preserved, is_malformed=true, provenance=INFERRED."""
    payload_no_ts = {
        "event_type": "AUTH_FAILURE",
        "severity": "WARN",
        "source": "auth-service",
        "message": "User 'admin' failed login attempt (invalid password)"
    }

    response = client.post("/api/logs/ingest", json=[payload_no_ts])
    assert response.status_code == 200
    data = response.json()

    assert data["total_received"] == 1
    assert data["ingested_count"] == 1
    assert data["malformed_count"] == 1

    log = data["logs"][0]
    assert log["is_malformed"] is True
    assert log["timestamp_provenance"] == "INFERRED"
    assert log["timestamp"] is not None
    assert "Missing or unparseable timestamp" in log["validation_notes"]
    assert "User 'admin' failed login attempt" in log["raw_data"]


def test_missing_required_fields(client):
    """Test handling of logs missing required fields (event_type, severity, source)."""
    malformed_payload = {
        "message": "Something went wrong in worker process"
    }

    response = client.post("/api/logs/ingest", json=[malformed_payload])
    assert response.status_code == 200
    data = response.json()

    assert data["total_received"] == 1
    assert data["malformed_count"] == 1

    log = data["logs"][0]
    assert log["is_malformed"] is True
    assert log["timestamp_provenance"] == "INFERRED"
    assert log["severity"] == "UNKNOWN"
    assert log["source"] == "unknown-source"
    assert log["event_type"] == "GENERAL_LOG"
    assert log["validation_notes"] is not None


def test_empty_dataset_handling(client):
    """Test empty payload, empty list, and empty string ingestion."""
    res1 = client.post("/api/logs/ingest", json=[])
    assert res1.status_code == 200
    d1 = res1.json()
    assert d1["total_received"] == 0
    assert d1["ingested_count"] == 0

    res2 = client.post("/api/logs/ingest", json={})
    assert res2.status_code == 200
    d2 = res2.json()
    assert d2["total_received"] == 0
    assert d2["ingested_count"] == 0


def test_log_retrieval_and_filtering(client):
    """Test GET /api/logs pagination, filtering, and GET /api/logs/{id}."""
    batch = [
        {"timestamp": "2026-08-24T10:00:00Z", "event_type": "LOGIN", "severity": "INFO", "source": "auth-service", "message": "User login success"},
        {"timestamp": "2026-08-24T10:05:00Z", "event_type": "DB_QUERY", "severity": "ERROR", "source": "db-cluster", "message": "Database query timeout after 30s"},
        {"message": "Raw malformed line without fields"}
    ]
    client.post("/api/logs/ingest", json=batch)

    # 1. GET all logs
    res = client.get("/api/logs")
    assert res.status_code == 200
    data = res.json()
    assert data["total"] == 3
    assert len(data["logs"]) == 3

    # 2. Filter by severity
    res_err = client.get("/api/logs?severity=ERROR")
    assert res_err.status_code == 200
    d_err = res_err.json()
    assert d_err["total"] == 1
    assert d_err["logs"][0]["source"] == "db-cluster"

    # 3. Filter by malformed
    res_mal = client.get("/api/logs?is_malformed=true")
    assert res_mal.status_code == 200
    d_mal = res_mal.json()
    assert d_mal["total"] == 1

    # 4. Search query
    res_search = client.get("/api/logs?search=timeout")
    assert res_search.status_code == 200
    d_search = res_search.json()
    assert d_search["total"] == 1

    # 5. GET /api/logs/{id}
    first_id = data["logs"][0]["id"]
    res_id = client.get(f"/api/logs/{first_id}")
    assert res_id.status_code == 200
    assert res_id.json()["id"] == first_id

    # 6. GET /api/logs/999999 (404)
    res_404 = client.get("/api/logs/999999")
    assert res_404.status_code == 404


def test_get_logs_serialization_with_anomalies(client):
    """Regression Test: Verify GET /api/logs serializes logs joined with Anomaly records without InstanceState ORM errors."""
    now = datetime.now(timezone.utc)
    logs = [
        {"timestamp": (now + timedelta(seconds=i)).isoformat(), "event_type": "BURST", "severity": "CRITICAL", "source": "svc-a", "message": f"Critical burst #{i}"}
        for i in range(10)
    ]
    client.post("/api/logs/ingest", json=logs)
    client.post("/api/anomalies/detect")

    res = client.get("/api/logs?page=1&page_size=10")
    assert res.status_code == 200
    data = res.json()

    assert "total" in data
    assert "page" in data
    assert "page_size" in data
    assert "pages" in data
    assert "logs" in data
    assert data["total"] == 10
    assert len(data["logs"]) == 10

    # Ensure anomaly relation is clean and validated
    anom_logs = [l for l in data["logs"] if l.get("anomaly") is not None]
    assert len(anom_logs) > 0
    first_anom = anom_logs[0]["anomaly"]
    assert "anomaly_score" in first_anom
    assert "flagged_reason" in first_anom
    assert isinstance(first_anom["detection_methods"], list)
    assert isinstance(first_anom["contributing_signals"], dict)


def test_csv_upload_valid(client):
    """Test POST /api/logs/upload-csv with valid CSV data."""
    csv_content = (
        "timestamp,source,event_type,severity,message\n"
        "2026-08-24T12:00:00Z,auth-service,LOGIN,INFO,User logged in\n"
        "2026-08-24T12:05:00Z,order-service,CHECKOUT,ERROR,Payment failed\n"
    )
    files = {"file": ("test_logs.csv", io.BytesIO(csv_content.encode("utf-8")), "text/csv")}

    res = client.post("/api/logs/upload-csv", files=files)
    assert res.status_code == 200
    data = res.json()

    assert data["filename"] == "test_logs.csv"
    assert data["total_received"] == 2
    assert data["ingested_count"] == 2
    assert data["malformed_count"] == 0
    assert data["sources_count"] == 2
    assert data["time_range"] is not None


def test_csv_upload_malformed_and_missing_fields(client):
    """Test POST /api/logs/upload-csv with malformed rows and missing timestamps."""
    csv_content = (
        "timestamp,source,event_type,severity,message\n"
        "2026-08-24T12:00:00Z,auth-service,LOGIN,INFO,User logged in\n"
        ",worker-queue,BACKGROUND_JOB,INFO,Job processed without timestamp\n"
    )
    files = {"file": ("malformed.csv", io.BytesIO(csv_content.encode("utf-8")), "text/csv")}

    res = client.post("/api/logs/upload-csv", files=files)
    assert res.status_code == 200
    data = res.json()

    assert data["total_received"] == 2
    assert data["malformed_count"] >= 1


def test_csv_upload_invalid_extension(client):
    """Test POST /api/logs/upload-csv with non-CSV file extension returns 400."""
    files = {"file": ("logs.txt", io.BytesIO(b"random text content"), "text/plain")}

    res = client.post("/api/logs/upload-csv", files=files)
    assert res.status_code == 400
    assert "Only CSV dataset files (.csv) are accepted" in res.json()["detail"]
