from typing import Tuple, List

VALID_SEVERITIES = {"INFO", "WARN", "WARNING", "ERROR", "CRITICAL", "FATAL", "DEBUG", "UNKNOWN"}

def normalize_severity(severity_str: str) -> Tuple[str, bool]:
    """
    Normalizes severity string to one of standard values: INFO, WARN, ERROR, CRITICAL, UNKNOWN.
    Returns (normalized_severity, was_modified_or_unknown).
    """
    if not severity_str:
        return "UNKNOWN", True

    sev = severity_str.strip().upper()
    if sev in ("WARN", "WARNING"):
        return "WARN", False
    if sev in ("FATAL", "CRITICAL"):
        return "CRITICAL", False
    if sev in ("ERROR", "ERR"):
        return "ERROR", False
    if sev in ("INFO", "INFORMATIONAL", "DEBUG"):
        return "INFO", False
    
    return "UNKNOWN", True
