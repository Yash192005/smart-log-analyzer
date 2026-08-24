import json
import re
from datetime import datetime, timezone
from typing import Dict, Any, Union, List
from dateutil import parser as dateutil_parser
from app.ingestion.validator import normalize_severity

def parse_single_entry(raw_entry: Union[Dict[str, Any], str]) -> Dict[str, Any]:
    """
    Parses a single raw log entry (dict or raw text string).
    Preserves raw_data completely.
    Handles missing timestamps, malformed fields, and logs validation notes.
    """
    validation_notes: List[str] = []
    is_malformed = False

    # 1. Capture exact raw_data
    if isinstance(raw_entry, dict):
        try:
            raw_data_str = json.dumps(raw_entry, default=str)
        except Exception:
            raw_data_str = str(raw_entry)
        data_dict = dict(raw_entry)
    elif isinstance(raw_entry, str):
        raw_data_str = raw_entry
        # Try JSON parse first
        try:
            data_dict = json.loads(raw_entry)
            if not isinstance(data_dict, dict):
                data_dict = {"message": raw_entry}
        except Exception:
            # Not JSON, treat as raw text line
            data_dict = _parse_text_log_line(raw_entry)
    else:
        raw_data_str = str(raw_entry)
        data_dict = {"message": raw_data_str}
        is_malformed = True
        validation_notes.append("Input entry was not a JSON object or string.")

    # 2. Timestamp Parsing & Provenance
    ts_val = data_dict.get("timestamp") or data_dict.get("time") or data_dict.get("datetime")
    parsed_timestamp = None
    timestamp_provenance = "ORIGINAL"

    if ts_val:
        if isinstance(ts_val, datetime):
            parsed_timestamp = ts_val
        elif isinstance(ts_val, (int, float)):
            # Epoch timestamp (seconds or milliseconds)
            try:
                if ts_val > 1e11:  # Milliseconds
                    ts_val = ts_val / 1000.0
                parsed_timestamp = datetime.fromtimestamp(ts_val, tz=timezone.utc)
            except Exception as e:
                validation_notes.append(f"Failed to parse numeric epoch timestamp '{ts_val}': {str(e)}")
        elif isinstance(ts_val, str) and ts_val.strip():
            try:
                parsed_timestamp = dateutil_parser.parse(ts_val)
                # Ensure timezone aware UTC
                if parsed_timestamp.tzinfo is None:
                    parsed_timestamp = parsed_timestamp.replace(tzinfo=timezone.utc)
            except Exception as e:
                validation_notes.append(f"Failed to parse timestamp string '{ts_val}': {str(e)}")

    if parsed_timestamp is None:
        is_malformed = True
        timestamp_provenance = "INFERRED"
        parsed_timestamp = datetime.now(timezone.utc)
        validation_notes.append("Missing or unparseable timestamp; inferred current server UTC time.")

    # 3. Severity Parsing
    raw_severity = data_dict.get("severity") or data_dict.get("level") or data_dict.get("log_level")
    if not raw_severity:
        severity = "UNKNOWN"
        is_malformed = True
        validation_notes.append("Missing required field 'severity'. Defaulted to 'UNKNOWN'.")
    else:
        severity, modified = normalize_severity(str(raw_severity))
        if modified and severity == "UNKNOWN":
            is_malformed = True
            validation_notes.append(f"Unrecognized severity value '{raw_severity}'. Defaulted to 'UNKNOWN'.")

    # 4. Source Parsing
    source = data_dict.get("source") or data_dict.get("service") or data_dict.get("host") or data_dict.get("app")
    if not source or not str(source).strip():
        source = "unknown-source"
        is_malformed = True
        validation_notes.append("Missing required field 'source'. Defaulted to 'unknown-source'.")
    else:
        source = str(source).strip()

    # 5. Event Type Parsing
    event_type = data_dict.get("event_type") or data_dict.get("type") or data_dict.get("event")
    if not event_type or not str(event_type).strip():
        event_type = "GENERAL_LOG"
        is_malformed = True
        validation_notes.append("Missing required field 'event_type'. Defaulted to 'GENERAL_LOG'.")
    else:
        event_type = str(event_type).strip().upper()

    # 6. Message Parsing
    message = data_dict.get("message") or data_dict.get("msg") or data_dict.get("log") or data_dict.get("text")
    if not message or not str(message).strip():
        message = "[No message text provided]"
        is_malformed = True
        validation_notes.append("Missing required field 'message'. Defaulted to fallback notice.")
    else:
        message = str(message).strip()

    return {
        "timestamp": parsed_timestamp,
        "timestamp_provenance": timestamp_provenance,
        "event_type": event_type,
        "severity": severity,
        "source": source,
        "message": message,
        "raw_data": raw_data_str,
        "is_malformed": is_malformed,
        "validation_notes": "; ".join(validation_notes) if validation_notes else None
    }


def _parse_text_log_line(text_line: str) -> Dict[str, Any]:
    """
    Regex fallback parser for raw unstructured log text lines.
    Pattern: [TIMESTAMP] [SEVERITY] [SOURCE] MESSAGE
    """
    pattern = r'^(?:\[?(?P<timestamp>\d{4}-\d{2}-\d{2}[T ]\d{2}:\d{2}:\d{2}(?:\.\d+)?(?:Z|[+-]\d{2}:?\d{2})?)\]?\s+)?(?:\[(?P<severity>INFO|WARN|WARNING|ERROR|CRITICAL|FATAL|DEBUG)\]\s+)?(?:(?P<source>[\w\.\-]+):\s+)?(?P<message>.*)$'
    match = re.match(pattern, text_line.strip(), re.IGNORECASE)
    
    if match:
        data = match.groupdict()
        return {k: v for k, v in data.items() if v is not None}
    
    return {"message": text_line}


def parse_ingest_payload(payload: Any) -> List[Dict[str, Any]]:
    """
    Parses any incoming ingestion payload (single object, list of objects, or raw block string).
    Returns a list of parsed log dictionaries ready for database insertion.
    """
    if payload is None:
        return []

    entries_to_process = []

    if isinstance(payload, dict):
        if not payload:
            return []
        if "logs" in payload and isinstance(payload["logs"], list):
            entries_to_process = payload["logs"]
        else:
            entries_to_process = [payload]
    elif isinstance(payload, list):
        entries_to_process = payload
    elif isinstance(payload, str):
        stripped = payload.strip()
        if not stripped:
            return []
        try:
            parsed_json = json.loads(stripped)
            return parse_ingest_payload(parsed_json)
        except Exception:
            lines = [line.strip() for line in stripped.splitlines() if line.strip()]
            entries_to_process = lines
    else:
        entries_to_process = [payload]

    results = []
    for entry in entries_to_process:
        parsed = parse_single_entry(entry)
        results.append(parsed)

    return results
