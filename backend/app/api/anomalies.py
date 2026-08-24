import json
import math
from typing import Optional, List, Dict, Any
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session, joinedload
from sqlalchemy import desc, asc, func

from app.database import get_db
from app.models import Anomaly, Log
from app.schemas import (
    AnomalyResponse,
    LogResponse,
    DetectionResponse,
    AnomalyStatsResponse,
    AnomalyDetailResponse,
    AnomalyPaginatedResponse
)
from app.detector.engine import AnomalyDetectorEngine
from app.ai.client import GeminiAIClient

router = APIRouter(prefix="/api/anomalies", tags=["Anomalies"])


def get_surrounding_context_logs(db: Session, target_log: Log, window_size: int = 5) -> List[Log]:
    """
    Fetches ±window_size logs chronologically surrounding target_log.
    """
    before_logs = (
        db.query(Log)
        .filter(Log.timestamp <= target_log.timestamp)
        .order_by(desc(Log.timestamp), desc(Log.id))
        .limit(window_size + 1)
        .all()
    )

    after_logs = (
        db.query(Log)
        .filter(Log.timestamp >= target_log.timestamp)
        .order_by(asc(Log.timestamp), asc(Log.id))
        .limit(window_size + 1)
        .all()
    )

    combined_dict = {l.id: l for l in (before_logs + after_logs)}
    combined_list = list(combined_dict.values())
    combined_list.sort(key=lambda x: (x.timestamp, x.id))
    return combined_list


def format_anomaly_response(anomaly: Anomaly) -> Dict[str, Any]:
    """Helper to convert Anomaly model + JSON string columns into dictionary for schema response."""
    data = {
        "id": anomaly.id,
        "log_id": anomaly.log_id,
        "anomaly_score": anomaly.anomaly_score,
        "flagged_reason": anomaly.flagged_reason,
        "ai_explanation": anomaly.ai_explanation,
        "ai_root_cause": anomaly.ai_root_cause,
        "ai_recommended_steps": anomaly.ai_recommended_steps,
        "ai_status": anomaly.ai_status,
        "ai_error_message": anomaly.ai_error_message,
        "created_at": anomaly.created_at
    }

    try:
        data["detection_methods"] = json.loads(anomaly.detection_methods)
    except Exception:
        data["detection_methods"] = [anomaly.detection_methods] if anomaly.detection_methods else []

    try:
        data["contributing_signals"] = json.loads(anomaly.contributing_signals)
    except Exception:
        data["contributing_signals"] = {}

    if anomaly.log:
        data["log"] = LogResponse.model_validate(anomaly.log)

    return data


@router.post("/detect", response_model=DetectionResponse)
def trigger_detection(
    force_rescan: bool = Query(False, description="Rescan all logs even if previously processed"),
    db: Session = Depends(get_db)
):
    """
    Triggers custom non-AI algorithmic detection scan over ingested logs.
    Flags entries exceeding 0.65 threshold and persists anomaly score & evidence.
    """
    result = AnomalyDetectorEngine.run_detection(db, force_rescan=force_rescan)
    return DetectionResponse(
        status="success",
        message=f"Detection complete. Scanned {result['scanned_count']} logs, detected {result['anomalies_detected']} anomalies.",
        scanned_count=result["scanned_count"],
        anomalies_detected=result["anomalies_detected"]
    )


@router.get("", response_model=AnomalyPaginatedResponse)
def get_anomalies(
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=500),
    min_score: Optional[float] = Query(None, ge=0.0, le=1.0),
    search: Optional[str] = Query(None),
    db: Session = Depends(get_db)
):
    """
    List all flagged anomalies with pagination and score filtering.
    """
    query = db.query(Anomaly).options(joinedload(Anomaly.log))

    if min_score is not None:
        query = query.filter(Anomaly.anomaly_score >= min_score)

    if search:
        search_fmt = f"%{search}%"
        query = query.join(Log, Anomaly.log_id == Log.id).filter(
            Log.source.like(search_fmt) |
            Log.message.like(search_fmt) |
            Anomaly.flagged_reason.like(search_fmt)
        )

    total = query.count()
    pages = math.ceil(total / page_size) if total > 0 else 1
    offset = (page - 1) * page_size

    anomalies = query.order_by(desc(Anomaly.anomaly_score), desc(Anomaly.created_at)).offset(offset).limit(page_size).all()

    formatted_anomalies = []
    for a in anomalies:
        formatted_anomalies.append(AnomalyDetailResponse.model_validate(format_anomaly_response(a)))

    return AnomalyPaginatedResponse(
        total=total,
        page=page,
        page_size=page_size,
        pages=pages,
        anomalies=formatted_anomalies
    )


@router.get("/stats", response_model=AnomalyStatsResponse)
def get_anomaly_stats(db: Session = Depends(get_db)):
    """
    Summary dashboard metrics with SQL aggregation for all logs.
    """
    total_logs = db.query(Log).count()
    malformed_logs = db.query(Log).filter(Log.is_malformed == True).count()
    total_anomalies = db.query(Anomaly).count()

    critical_anomalies = db.query(Anomaly).join(Log, Anomaly.log_id == Log.id).filter(Log.severity == "CRITICAL").count()

    avg_score_res = db.query(func.avg(Anomaly.anomaly_score)).scalar()
    avg_score = round(float(avg_score_res), 3) if avg_score_res else 0.0

    # Aggregate severity counts across all logs in database
    sev_rows = db.query(Log.severity, func.count(Log.id)).group_by(Log.severity).all()
    severity_counts = {r[0]: r[1] for r in sev_rows}

    # Aggregate top log sources across all logs in database
    src_rows = db.query(Log.source, func.count(Log.id)).group_by(Log.source).order_by(desc(func.count(Log.id))).limit(5).all()
    top_sources = [{"source": r[0], "count": r[1]} for r in src_rows]

    return AnomalyStatsResponse(
        total_logs=total_logs,
        malformed_logs=malformed_logs,
        total_anomalies=total_anomalies,
        critical_anomalies=critical_anomalies,
        avg_anomaly_score=avg_score,
        severity_counts=severity_counts,
        top_sources=top_sources
    )


@router.get("/{anomaly_id}", response_model=AnomalyDetailResponse)
def get_anomaly_by_id(anomaly_id: int, db: Session = Depends(get_db)):
    """
    Get single anomaly by ID with attached Log details and surrounding context timeline.
    """
    anomaly = db.query(Anomaly).options(joinedload(Anomaly.log)).filter(Anomaly.id == anomaly_id).first()
    if not anomaly:
        raise HTTPException(status_code=404, detail=f"Anomaly with ID {anomaly_id} not found.")

    res_data = format_anomaly_response(anomaly)
    if anomaly.log:
        context_logs = get_surrounding_context_logs(db, anomaly.log, window_size=5)
        res_data["context_logs"] = [LogResponse.model_validate(l) for l in context_logs]

    return AnomalyDetailResponse.model_validate(res_data)


@router.post("/{anomaly_id}/analyze-ai", response_model=AnomalyDetailResponse)
def analyze_anomaly_ai(
    anomaly_id: int,
    use_mock: bool = Query(False, description="Use mock mode for testing without calling real Gemini API"),
    db: Session = Depends(get_db)
):
    """
    Trigger Google Gemini AI investigation for an ALREADY-FLAGGED anomaly.
    Feeds target log, detection evidence, and ±5 surrounding context logs.
    Persists explanation, root cause, and next steps in anomalies table.
    """
    anomaly = db.query(Anomaly).options(joinedload(Anomaly.log)).filter(Anomaly.id == anomaly_id).first()
    if not anomaly:
        raise HTTPException(status_code=404, detail=f"Anomaly with ID {anomaly_id} not found. AI can only analyze existing anomalies.")

    target_log = anomaly.log
    if not target_log:
        raise HTTPException(status_code=400, detail="Associated log entry missing for anomaly.")

    context_logs = get_surrounding_context_logs(db, target_log, window_size=5)

    ai_result = GeminiAIClient.analyze_anomaly(anomaly, target_log, context_logs, use_mock=use_mock)

    anomaly.ai_explanation = ai_result.get("explanation")
    anomaly.ai_root_cause = ai_result.get("likely_root_cause")
    anomaly.ai_recommended_steps = ai_result.get("recommended_next_steps")
    anomaly.ai_status = ai_result.get("ai_status", "FAILED")
    anomaly.ai_error_message = ai_result.get("ai_error_message")

    db.commit()
    db.refresh(anomaly)

    res_data = format_anomaly_response(anomaly)
    res_data["context_logs"] = [LogResponse.model_validate(l) for l in context_logs]
    return AnomalyDetailResponse.model_validate(res_data)
