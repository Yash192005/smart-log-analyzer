import numpy as np
from typing import List, Dict
from sklearn.ensemble import IsolationForest
from app.models import Log
from app.detector.signals import calc_severity_signal, ensure_utc

def extract_features(log: Log, all_logs: List[Log]) -> List[float]:
    """
    Extracts 4 numerical feature vector per log for Isolation Forest:
    1. severity_weight (0.0 to 1.0)
    2. message_length (0.0 to 1.0)
    3. source_freq_ratio (0.0 to 1.0)
    4. time_delta_sec (0.0 to 1.0)
    """
    total = float(len(all_logs)) if all_logs else 1.0

    sev_w = calc_severity_signal(log.severity)
    msg_len = min(1.0, len(log.message) / 300.0)

    source_count = sum(1 for l in all_logs if l.source == log.source)
    source_ratio = source_count / total

    log_ts = ensure_utc(log.timestamp)
    same_source_logs = sorted(
        [l for l in all_logs if l.source == log.source and ensure_utc(l.timestamp) <= log_ts],
        key=lambda x: ensure_utc(x.timestamp)
    )
    if len(same_source_logs) >= 2:
        idx = same_source_logs.index(log) if log in same_source_logs else len(same_source_logs) - 1
        if idx > 0:
            delta = (ensure_utc(same_source_logs[idx].timestamp) - ensure_utc(same_source_logs[idx - 1].timestamp)).total_seconds()
            time_delta = min(1.0, max(0.0, delta / 60.0))
        else:
            time_delta = 1.0
    else:
        time_delta = 1.0

    return [sev_w, msg_len, source_ratio, time_delta]


def calc_isolation_forest_signals(all_logs: List[Log]) -> Dict[int, float]:
    """
    Fits scikit-learn Isolation Forest on all logs and returns dict mapping log.id -> S_iforest score [0.0, 1.0].
    """
    if not all_logs:
        return {}

    feature_matrix = [extract_features(l, all_logs) for l in all_logs]
    X = np.array(feature_matrix)

    if len(all_logs) >= 5:
        try:
            model = IsolationForest(
                n_estimators=50,
                contamination=0.1,
                random_state=42
            )
            model.fit(X)
            raw_scores = model.decision_function(X)

            min_score = np.min(raw_scores)
            max_score = np.max(raw_scores)
            range_score = max_score - min_score

            scores_dict = {}
            for idx, log in enumerate(all_logs):
                if range_score > 1e-5:
                    norm_score = 1.0 - ((raw_scores[idx] - min_score) / range_score)
                else:
                    norm_score = 0.2
                scores_dict[log.id] = round(float(min(1.0, max(0.0, norm_score))), 4)
            return scores_dict
        except Exception:
            pass

    scores_dict = {}
    for idx, log in enumerate(all_logs):
        vec = feature_matrix[idx]
        fallback_score = (vec[0] * 0.4) + (vec[1] * 0.3) + ((1.0 - vec[3]) * 0.3)
        scores_dict[log.id] = round(float(min(1.0, max(0.0, fallback_score))), 4)

    return scores_dict
