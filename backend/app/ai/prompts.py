import json
from typing import Dict, Any, List
from app.models import Log, Anomaly

def build_investigation_prompt(
    anomaly: Anomaly,
    target_log: Log,
    context_logs: List[Log]
) -> str:
    """
    Constructs a structured prompt for Google Gemini AI to analyze an already-flagged anomaly.
    Explicitly instructs Gemini that the anomaly is ALREADY detected and requires evidence interpretation.
    """
    try:
        detection_methods = json.loads(anomaly.detection_methods)
    except Exception:
        detection_methods = [anomaly.detection_methods]

    try:
        contributing_signals = json.loads(anomaly.contributing_signals)
    except Exception:
        contributing_signals = {}

    context_formatted = []
    for l in context_logs:
        context_formatted.append({
            "log_id": l.id,
            "timestamp": l.timestamp.isoformat() if l.timestamp else "N/A",
            "severity": l.severity,
            "source": l.source,
            "event_type": l.event_type,
            "message": l.message,
            "is_target_anomaly": (l.id == target_log.id)
        })

    prompt = f"""
SYSTEM INSTRUCTION / CRITICAL AI BOUNDARY:
You are an expert Reliability & DevOps AI Investigator.
IMPORTANT: The log entry below has ALREADY been detected and flagged as anomalous by our deterministic custom multi-signal anomaly engine.
You MUST NOT attempt to decide, evaluate, or dispute whether this log is anomalous.
Your ONLY role is to analyze the provided evidence, examine the surrounding chronological log context, and generate a structured root-cause investigation report.

RULES:
1. Explain the supplied evidence clearly in plain English.
2. Distinguish likely root causes from confirmed facts.
3. Do NOT invent facts or assumptions that are unsupported by the provided log text or surrounding context.
4. Provide concrete, actionable, numbered investigation or remediation steps.
5. You MUST return your analysis strictly as a JSON object with keys: "explanation", "likely_root_cause", "recommended_next_steps".

--- TARGET ANOMALY ENTRY ---
Log ID: {target_log.id}
Timestamp: {target_log.timestamp}
Source Service: {target_log.source}
Event Type: {target_log.event_type}
Severity: {target_log.severity}
Message: {target_log.message}
Raw Payload: {target_log.raw_data}

--- ALGORITHMIC DETECTION EVIDENCE ---
Anomaly Score: {anomaly.anomaly_score:.4f} (Threshold >= 0.65)
Flagged Reason: {anomaly.flagged_reason}
Detection Methods Triggered: {json.dumps(detection_methods)}
Contributing Signal Scores: {json.dumps(contributing_signals, indent=2)}

--- SURROUNDING LOG TIMELINE CONTEXT (±5 LOGS) ---
{json.dumps(context_formatted, indent=2)}

--- REQUIRED OUTPUT JSON FORMAT ---
{{
  "explanation": "Plain-English explanation of why the algorithms flagged this event and what the timeline context indicates.",
  "likely_root_cause": "The most probable root cause based strictly on the available log evidence.",
  "recommended_next_steps": "Actionable, step-by-step technical instructions to resolve or investigate further."
}}
"""
    return prompt.strip()
