import json
import os
from typing import Dict, Any, List, Optional
from google import genai
from google.genai import types

from app.config import settings
from app.models import Log, Anomaly
from app.ai.prompts import build_investigation_prompt

class GeminiAIClient:
    """
    Google Gemini AI Service Wrapper utilizing google-genai SDK.
    Executed strictly post-detection to analyze pre-flagged anomalies.
    """

    @staticmethod
    def analyze_anomaly(
        anomaly: Anomaly,
        target_log: Log,
        context_logs: List[Log],
        use_mock: bool = False
    ) -> Dict[str, Any]:
        """
        Invokes Gemini API with anomaly evidence and surrounding context logs.
        Returns structured analysis and status (COMPLETED, MOCKED, or FAILED).
        """
        api_key = settings.GEMINI_API_KEY or os.getenv("GEMINI_API_KEY", "")

        prompt = build_investigation_prompt(anomaly, target_log, context_logs)

        # 1. Mock Mode (Explicitly requested or missing API key)
        if use_mock or not api_key:
            return GeminiAIClient._generate_mock_analysis(anomaly, target_log)

        # 2. Real Gemini API Call via google-genai SDK
        try:
            client = genai.Client(api_key=api_key)
            # Try gemini-2.5-flash model first, fallback to gemini-1.5-flash
            model_name = "gemini-2.5-flash"
            
            response = client.models.generate_content(
                model=model_name,
                contents=prompt,
                config=types.GenerateContentConfig(
                    response_mime_type="application/json",
                    temperature=0.2
                )
            )

            response_text = response.text if response and response.text else ""
            parsed_json = json.loads(response_text)

            explanation = parsed_json.get("explanation", "AI investigation completed.")
            root_cause = parsed_json.get("likely_root_cause", "Analysis of evidence indicates service disruption.")
            next_steps = parsed_json.get("recommended_next_steps", "1. Inspect service logs.\n2. Verify resource utilization.")

            return {
                "explanation": explanation,
                "likely_root_cause": root_cause,
                "recommended_next_steps": str(next_steps) if isinstance(next_steps, str) else json.dumps(next_steps),
                "ai_status": "COMPLETED",
                "ai_error_message": None
            }

        except Exception as e:
            # Failure Resilience: Preserve anomaly, mark FAILED, log error message
            return {
                "explanation": None,
                "likely_root_cause": None,
                "recommended_next_steps": None,
                "ai_status": "FAILED",
                "ai_error_message": f"Gemini API Error: {str(e)}"
            }

    @staticmethod
    def _generate_mock_analysis(anomaly: Anomaly, target_log: Log) -> Dict[str, Any]:
        """
        Deterministic mock response generator for development / offline testing.
        Explicitly flags output as MOCKED.
        """
        source = target_log.source
        event = target_log.event_type
        score = anomaly.anomaly_score

        return {
            "explanation": f"[MOCKED DEMO ANALYSIS] Flagged by deterministic algorithm (score: {score:.2f}). Service '{source}' emitted unexpected event '{event}' under high volume load.",
            "likely_root_cause": f"[MOCKED DEMO ANALYSIS] Probable resource contention or authentication failure wave in service '{source}'.",
            "recommended_next_steps": f"[MOCKED DEMO ANALYSIS]\n1. Check status of '{source}' service.\n2. Review error rate metrics around {target_log.timestamp}.\n3. Verify network connection and database pool parameters.",
            "ai_status": "MOCKED",
            "ai_error_message": None
        }
