import json
from typing import List, Dict, Tuple, Any, Optional
from sqlalchemy.orm import Session

from app.models import Log, Anomaly
from app.detector.signals import (
    calc_severity_signal,
    calc_frequency_signal,
    calc_zscore_signal,
    calc_rarity_signal
)
from app.detector.isolation_forest import calc_isolation_forest_signals

WEIGHT_FREQ = 0.25
WEIGHT_ZSCORE = 0.25
WEIGHT_IFOREST = 0.20
WEIGHT_RARITY = 0.15
WEIGHT_SEVERITY = 0.15

ANOMALY_THRESHOLD = 0.65


def evaluate_single_log(
    target_log: Log,
    all_logs: List[Log],
    iforest_scores: Dict[int, float]
) -> Tuple[float, Dict[str, float], List[str], str, bool]:
    """
    Evaluates a single log record using the approved 5-signal weighted formula:
    Final Score = 0.25*S_freq + 0.25*S_zscore + 0.20*S_iforest + 0.15*S_rarity + 0.15*S_severity
    Returns: (final_score, contributing_signals, detection_methods, flagged_reason, is_anomaly)
    """
    s_freq = calc_frequency_signal(target_log, all_logs)
    s_zscore = calc_zscore_signal(target_log, all_logs)
    s_iforest = iforest_scores.get(target_log.id, 0.2)
    s_rarity = calc_rarity_signal(target_log, all_logs)
    s_severity = calc_severity_signal(target_log.severity)

    final_score = (
        (WEIGHT_FREQ * s_freq) +
        (WEIGHT_ZSCORE * s_zscore) +
        (WEIGHT_IFOREST * s_iforest) +
        (WEIGHT_RARITY * s_rarity) +
        (WEIGHT_SEVERITY * s_severity)
    )
    final_score = round(float(final_score), 4)

    contributing_signals = {
        "frequency_spike": round(float(s_freq), 4),
        "z_score_deviation": round(float(s_zscore), 4),
        "isolation_forest": round(float(s_iforest), 4),
        "source_rarity": round(float(s_rarity), 4),
        "severity_signal": round(float(s_severity), 4)
    }

    methods = []
    if s_freq >= 0.5:
        methods.append("Frequency_Spike")
    if s_zscore >= 0.5:
        methods.append("ZScore_Deviation")
    if s_iforest >= 0.5:
        methods.append("Isolation_Forest")
    if s_rarity >= 0.5:
        methods.append("Source_Rarity")
    if s_severity >= 0.7:
        methods.append("High_Severity")

    if not methods:
        methods.append("Composite_Weighted_Engine")

    reason_parts = []
    if s_freq >= 0.5:
        reason_parts.append(f"high frequency burst spike ({s_freq:.2f})")
    if s_zscore >= 0.5:
        reason_parts.append(f"z-score volume deviation ({s_zscore:.2f})")
    if s_iforest >= 0.5:
        reason_parts.append(f"behavioral outlier in Isolation Forest ({s_iforest:.2f})")
    if s_rarity >= 0.5:
        reason_parts.append(f"rare event type '{target_log.event_type}' for source '{target_log.source}' ({s_rarity:.2f})")
    if s_severity >= 0.7:
        reason_parts.append(f"high severity '{target_log.severity}' ({s_severity:.2f})")

    if reason_parts:
        flagged_reason = f"Log flagged due to {', '.join(reason_parts)}. Composite score: {final_score:.2f} (threshold >= {ANOMALY_THRESHOLD})."
    else:
        flagged_reason = f"Elevated multi-signal behavioral score: {final_score:.2f} (threshold >= {ANOMALY_THRESHOLD})."

    is_anomaly = final_score >= ANOMALY_THRESHOLD
    return final_score, contributing_signals, methods, flagged_reason, is_anomaly


class AnomalyDetectorEngine:
    """
    Main detection coordinator engine.
    Scans unanalyzed log entries, applies 5-signal weighted evaluation, and persists flagged anomalies.
    """

    @staticmethod
    def run_detection(db: Session, force_rescan: bool = False) -> Dict[str, Any]:
        """
        Runs anomaly detection across database logs.
        Handles rescan safely by updating existing anomaly records without UNIQUE constraint violations.
        """
        all_logs = db.query(Log).order_by(Log.timestamp.asc()).all()
        if not all_logs:
            return {
                "scanned_count": 0,
                "anomalies_detected": 0,
                "anomalies": []
            }

        # Isolation Forest calculated once for entire corpus
        iforest_scores = calc_isolation_forest_signals(all_logs)

        # Map existing log_id -> Anomaly record to update on rescan
        existing_anomalies = {a.log_id: a for a in db.query(Anomaly).all()}

        newly_flagged_count = 0
        scanned_count = 0

        for log in all_logs:
            if log.id in existing_anomalies and not force_rescan:
                continue

            scanned_count += 1
            final_score, signals, methods, reason, is_anomaly = evaluate_single_log(
                log, all_logs, iforest_scores
            )

            if is_anomaly:
                if log.id in existing_anomalies:
                    # Update existing anomaly record on rescan
                    anomaly_rec = existing_anomalies[log.id]
                    anomaly_rec.anomaly_score = final_score
                    anomaly_rec.flagged_reason = reason
                    anomaly_rec.detection_methods = json.dumps(methods)
                    anomaly_rec.contributing_signals = json.dumps(signals)
                else:
                    # Create new anomaly record
                    anomaly_rec = Anomaly(
                        log_id=log.id,
                        anomaly_score=final_score,
                        flagged_reason=reason,
                        detection_methods=json.dumps(methods),
                        contributing_signals=json.dumps(signals),
                        ai_status="PENDING"
                    )
                    db.add(anomaly_rec)
                    existing_anomalies[log.id] = anomaly_rec
                
                newly_flagged_count += 1

        db.commit()

        return {
            "scanned_count": scanned_count,
            "anomalies_detected": newly_flagged_count
        }
