import math
from datetime import datetime, timedelta, timezone
from typing import List, Dict, Tuple
from app.models import Log

SEVERITY_WEIGHTS = {
    "INFO": 0.0,
    "WARN": 0.3,
    "ERROR": 0.7,
    "CRITICAL": 1.0,
    "UNKNOWN": 0.4
}

ERROR_EVENT_TYPES = {
    "AUTH_FAILURE", "DB_TIMEOUT", "HTTP_500", "HTTP_502", "HTTP_503",
    "RATE_LIMIT_EXCEEDED", "KERNEL_PANIC_WARN", "OUT_OF_MEMORY", "CONNECTION_REFUSED",
    "BURST", "SPIKE", "HTTP_REQUEST_BURST"
}


def ensure_utc(dt: datetime) -> datetime:
    """Ensures datetime object is timezone-aware UTC."""
    if dt is None:
        return datetime.now(timezone.utc)
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def calc_severity_signal(severity: str) -> float:
    """
    Calculates severity weight signal S_severity in range [0.0, 1.0].
    INFO=0.0, WARN=0.3, ERROR=0.7, CRITICAL=1.0.
    """
    if not severity:
        return 0.4
    sev_upper = severity.strip().upper()
    return SEVERITY_WEIGHTS.get(sev_upper, 0.4)


def calc_frequency_signal(target_log: Log, all_logs: List[Log], window_seconds: int = 30) -> float:
    """
    Calculates frequency burst signal S_freq in range [0.0, 1.0].
    Measures short-window log volume magnitude for the same source within [t - window, t + window].
    """
    if not all_logs:
        return 0.0

    target_ts = ensure_utc(target_log.timestamp)
    t_start = target_ts - timedelta(seconds=window_seconds)
    t_end = target_ts + timedelta(seconds=window_seconds)

    window_count = 0
    for l in all_logs:
        l_ts = ensure_utc(l.timestamp)
        if l.source == target_log.source and t_start <= l_ts <= t_end:
            window_count += 1

    score = min(1.0, max(0.0, window_count / 10.0))
    return round(score, 4)


def calc_zscore_signal(target_log: Log, all_logs: List[Log]) -> float:
    """
    Calculates Z-score deviation signal S_zscore in range [0.0, 1.0].
    Compares 1-minute bucket count for target_log's source against historical baseline.
    """
    if not all_logs or len(all_logs) < 2:
        return 0.0

    source_logs = [l for l in all_logs if l.source == target_log.source]
    if len(source_logs) < 2:
        return 0.0

    bucket_counts: Dict[str, int] = {}
    for l in source_logs:
        l_ts = ensure_utc(l.timestamp)
        bucket_key = l_ts.strftime("%Y-%m-%d %H:%M")
        bucket_counts[bucket_key] = bucket_counts.get(bucket_key, 0) + 1

    target_ts = ensure_utc(target_log.timestamp)
    target_bucket = target_ts.strftime("%Y-%m-%d %H:%M")
    x = bucket_counts.get(target_bucket, 1)

    counts = list(bucket_counts.values())
    if len(counts) <= 1:
        return min(1.0, max(0.0, (x - 1) / 5.0))

    mean = sum(counts) / float(len(counts))
    variance = sum((c - mean) ** 2 for c in counts) / float(len(counts))
    std = math.sqrt(variance)

    if std <= 1e-5:
        if x > mean:
            return min(1.0, (x - mean) / 3.0)
        return 0.0

    z_score = (x - mean) / std
    score = min(1.0, max(0.0, z_score / 2.5))
    return round(score, 4)


def calc_rarity_signal(target_log: Log, all_logs: List[Log]) -> float:
    """
    Calculates source/event_type rarity signal S_rarity in range [0.0, 1.0].
    Unprecedented, rare, or abnormal event types yield higher scores.
    """
    if not all_logs:
        return 0.5

    event_upper = target_log.event_type.strip().upper() if target_log.event_type else ""

    match_count = 0
    total_logs = len(all_logs)

    for l in all_logs:
        if l.source == target_log.source and l.event_type == target_log.event_type:
            match_count += 1

    ratio = match_count / float(total_logs)

    if match_count == 1:
        base_rarity = 1.0
    else:
        base_rarity = max(0.0, 1.0 - (ratio * 3.0))

    if event_upper in ERROR_EVENT_TYPES or any(k in event_upper for k in ["FAIL", "ERROR", "TIMEOUT", "BURST", "SPIKE"]):
        base_rarity = max(base_rarity, 0.75)

    return round(base_rarity, 4)
