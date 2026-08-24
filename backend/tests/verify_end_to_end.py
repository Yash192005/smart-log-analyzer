import sys
import os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

import json
from fastapi.testclient import TestClient
from app.main import app

def run_e2e_verification():
    print("=" * 60)
    print("STARTING END-TO-END WORKFLOW VERIFICATION")
    print("=" * 60)

    client = TestClient(app)

    # 1. Root Health Check
    res_root = client.get("/")
    assert res_root.status_code == 200, "Root endpoint failed"
    print("[OK] 1. Backend server health check passed.")

    # 2. Load Demo Dataset
    res_demo = client.post("/api/logs/generate-sample")
    assert res_demo.status_code == 200, "Generate sample logs failed"
    demo_data = res_demo.json()
    print(f"[OK] 2. Demo dataset loaded: {demo_data['total_received']} logs ingested ({demo_data['malformed_count']} malformed).")

    # 3. Run Anomaly Detection
    res_detect = client.post("/api/anomalies/detect?force_rescan=true")
    assert res_detect.status_code == 200, "Detection trigger failed"
    detect_data = res_detect.json()
    print(f"[OK] 3. Anomaly detection executed: Scanned {detect_data['scanned_count']} logs, detected {detect_data['anomalies_detected']} anomalies.")

    assert detect_data['anomalies_detected'] >= 4, "Expected at least 4 anomalies from synthetic demo dataset"

    # 4. Fetch Anomalies & Verify Evidence & Signals
    res_anoms = client.get("/api/anomalies")
    assert res_anoms.status_code == 200, "Fetch anomalies failed"
    anomalies = res_anoms.json()["anomalies"]
    
    first_anom = anomalies[0]
    print(f"[OK] 4. Anomaly evidence verified:")
    print(f"   - Anomaly ID: {first_anom['id']}")
    print(f"   - Anomaly Score: {first_anom['anomaly_score']} (Threshold >= 0.65)")
    print(f"   - Flagged Reason: {first_anom['flagged_reason']}")
    print(f"   - Triggered Methods: {first_anom['detection_methods']}")
    print(f"   - 5 Signals: {json.dumps(first_anom['contributing_signals'])}")

    signals = first_anom['contributing_signals']
    for sig_name in ["frequency_spike", "z_score_deviation", "isolation_forest", "source_rarity", "severity_signal"]:
        assert sig_name in signals, f"Missing signal {sig_name}"

    # 5. Fetch Single Anomaly Detail & Surrounding Context Timeline
    res_detail = client.get(f"/api/anomalies/{first_anom['id']}")
    assert res_detail.status_code == 200, "Fetch anomaly detail failed"
    detail_data = res_detail.json()
    assert "context_logs" in detail_data, "Context logs missing from detail view"
    print(f"[OK] 5. Surrounding context timeline verified ({len(detail_data['context_logs'])} context logs loaded).")

    # 6. Trigger AI Investigation (Mock Mode)
    res_ai_mock = client.post(f"/api/anomalies/{first_anom['id']}/analyze-ai?use_mock=true")
    assert res_ai_mock.status_code == 200, "AI Mock trigger failed"
    ai_mock_data = res_ai_mock.json()

    assert ai_mock_data["ai_status"] == "MOCKED", "Expected status MOCKED"
    assert "[MOCKED DEMO ANALYSIS]" in ai_mock_data["ai_explanation"]
    assert ai_mock_data["ai_root_cause"] is not None
    assert ai_mock_data["ai_recommended_steps"] is not None
    print(f"[OK] 6. AI Mock investigation verified (ai_status = MOCKED, structured output persisted).")

    # 7. Simulate AI Failure Resilience
    from unittest.mock import patch, MagicMock
    with patch("app.ai.client.genai.Client") as MockClient:
        mock_inst = MagicMock()
        mock_inst.models.generate_content.side_effect = Exception("API Key invalid or quota exceeded")
        MockClient.return_value = mock_inst

        with patch("app.ai.client.settings.GEMINI_API_KEY", "invalid_dummy_key"):
            res_ai_fail = client.post(f"/api/anomalies/{first_anom['id']}/analyze-ai?use_mock=false")
            assert res_ai_fail.status_code == 200
            ai_fail_data = res_ai_fail.json()

            assert ai_fail_data["ai_status"] == "FAILED", "Expected status FAILED on exception"
            assert "API Key invalid" in ai_fail_data["ai_error_message"]
            assert ai_fail_data["anomaly_score"] == first_anom["anomaly_score"], "Anomaly score must not change on failure"
            print("[OK] 7. AI Failure resilience verified (ai_status = FAILED, error message stored, anomaly score preserved).")

    # 8. Retry AI Analysis
    res_retry = client.post(f"/api/anomalies/{first_anom['id']}/analyze-ai?use_mock=true")
    assert res_retry.status_code == 200
    retry_data = res_retry.json()
    assert retry_data["ai_status"] == "MOCKED"
    print("[OK] 8. AI Analysis retry verified (recovered to MOCKED status).")

    print("=" * 60)
    print("END-TO-END VERIFICATION COMPLETED SUCCESSFULLY!")
    print("=" * 60)

if __name__ == "__main__":
    run_e2e_verification()
