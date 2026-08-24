import math
import csv
import io
import json
from datetime import datetime, timedelta, timezone
from typing import Optional, Any, List, Union, Dict
from fastapi import APIRouter, Depends, HTTPException, Query, Request, UploadFile, File
from sqlalchemy.orm import Session, joinedload
from sqlalchemy import or_, desc

from app.database import get_db
from app.models import Log, Anomaly
from app.schemas import LogResponse, LogPaginatedResponse, LogIngestResponse, CSVIngestResponse
from app.ingestion.parser import parse_ingest_payload

router = APIRouter(prefix="/api/logs", tags=["Logs"])


@router.post("/ingest", response_model=LogIngestResponse)
async def ingest_logs(request: Request, db: Session = Depends(get_db)):
    """
    Ingest single or batch log entries (JSON list, single object, or raw text block).
    Validates log structure, parses missing timestamps, flags malformed lines, and persists to DB.
    """
    try:
        body = await request.json()
    except Exception:
        raw_body = await request.body()
        body = raw_body.decode("utf-8") if raw_body else ""

    parsed_dicts = parse_ingest_payload(body)

    if not parsed_dicts:
        return LogIngestResponse(
            total_received=0,
            ingested_count=0,
            malformed_count=0,
            logs=[]
        )

    db_logs = []
    malformed_count = 0

    for item in parsed_dicts:
        if item.get("is_malformed"):
            malformed_count += 1

        db_log = Log(
            timestamp=item["timestamp"],
            timestamp_provenance=item["timestamp_provenance"],
            event_type=item["event_type"],
            severity=item["severity"],
            source=item["source"],
            message=item["message"],
            raw_data=item["raw_data"],
            is_malformed=item["is_malformed"],
            validation_notes=item.get("validation_notes")
        )
        db_logs.append(db_log)

    db.add_all(db_logs)
    db.commit()

    for log in db_logs:
        db.refresh(log)

    return LogIngestResponse(
        total_received=len(parsed_dicts),
        ingested_count=len(db_logs),
        malformed_count=malformed_count,
        logs=[LogResponse.model_validate(log) for log in db_logs]
    )


@router.post("/upload-csv", response_model=CSVIngestResponse)
async def upload_csv_logs(file: UploadFile = File(...), db: Session = Depends(get_db)):
    """
    Ingest logs from an uploaded CSV dataset file.
    Validates CSV headers, maps columns, processes rows via parse_ingest_payload, and persists to DB.
    """
    if not file.filename.lower().endswith(".csv"):
        raise HTTPException(status_code=400, detail="Only CSV dataset files (.csv) are accepted.")

    content = await file.read()
    if len(content) > 10 * 1024 * 1024:  # 10MB limit
        raise HTTPException(status_code=400, detail="Uploaded CSV file exceeds maximum size limit of 10MB.")

    try:
        text_content = content.decode("utf-8")
    except UnicodeDecodeError:
        try:
            text_content = content.decode("latin-1")
        except Exception:
            raise HTTPException(status_code=400, detail="Unable to decode CSV file encoding.")

    csv_io = io.StringIO(text_content)
    try:
        reader = csv.DictReader(csv_io)
        rows = [row for row in reader]
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Invalid CSV structure: {str(e)}")

    if not rows:
        return CSVIngestResponse(
            filename=file.filename,
            total_received=0,
            ingested_count=0,
            malformed_count=0,
            sources_count=0,
            time_range=None,
            logs=[]
        )

    # Convert CSV rows to ingest dicts
    payload_items = []
    for r in rows:
        row_dict = {k.strip().lower(): v.strip() if isinstance(v, str) else v for k, v in r.items() if k}
        
        item = {
            "timestamp": row_dict.get("timestamp"),
            "event_type": row_dict.get("event_type") or row_dict.get("event") or row_dict.get("type"),
            "severity": row_dict.get("severity") or row_dict.get("level"),
            "source": row_dict.get("source") or row_dict.get("service") or row_dict.get("host"),
            "message": row_dict.get("message") or row_dict.get("msg") or row_dict.get("log"),
            "raw_data": json.dumps(row_dict)
        }
        payload_items.append(item)

    parsed_dicts = parse_ingest_payload(payload_items)

    db_logs = []
    malformed_count = 0
    sources_set = set()
    timestamps_list = []

    for item in parsed_dicts:
        if item.get("is_malformed"):
            malformed_count += 1
        
        if item.get("source"):
            sources_set.add(item["source"])

        if item.get("timestamp"):
            timestamps_list.append(item["timestamp"])

        db_log = Log(
            timestamp=item["timestamp"],
            timestamp_provenance=item["timestamp_provenance"],
            event_type=item["event_type"],
            severity=item["severity"],
            source=item["source"],
            message=item["message"],
            raw_data=item["raw_data"],
            is_malformed=item["is_malformed"],
            validation_notes=item.get("validation_notes")
        )
        db_logs.append(db_log)

    db.add_all(db_logs)
    db.commit()

    for log in db_logs:
        db.refresh(log)

    time_range = None
    if timestamps_list:
        timestamps_list.sort()
        time_range = {
            "start": timestamps_list[0].isoformat(),
            "end": timestamps_list[-1].isoformat()
        }

    return CSVIngestResponse(
        filename=file.filename,
        total_received=len(payload_items),
        ingested_count=len(db_logs),
        malformed_count=malformed_count,
        sources_count=len(sources_set),
        time_range=time_range,
        logs=[LogResponse.model_validate(log) for log in db_logs]
    )


@router.post("/generate-sample", response_model=LogIngestResponse)
def generate_sample_logs(db: Session = Depends(get_db)):
    """
    Injects a rich realistic 6-scenario evaluation dataset into SQLite database.
    Scenarios: Normal Baseline, Request Burst, Auth Failure Wave, DB Pool Exhaustion, Unseen Event, Malformed Data.
    """
    now = datetime.now(timezone.utc)
    sample_items = []

    # 1. Normal Baseline Traffic (~15 logs)
    base_time = now - timedelta(minutes=45)
    for i in range(15):
        sample_items.append({
            "timestamp": (base_time + timedelta(minutes=i * 2)).isoformat(),
            "event_type": "HTTP_200",
            "severity": "INFO",
            "source": "nginx-proxy",
            "message": f"GET /api/v1/products/item-{100+i} 200 OK - 24ms"
        })

    # 2. Request Burst Attack (15 logs in 10s from nginx-proxy)
    burst_time = now - timedelta(minutes=15)
    for i in range(15):
        sample_items.append({
            "timestamp": (burst_time + timedelta(seconds=i)).isoformat(),
            "event_type": "HTTP_REQUEST_BURST",
            "severity": "INFO",
            "source": "nginx-proxy",
            "message": f"POST /api/v1/checkout/submit payload_size=1024KB rate_burst_seq={i}"
        })

    # 3. Auth Failure Wave (12 logs in 20s from auth-service)
    auth_time = now - timedelta(minutes=10)
    for i in range(12):
        sample_items.append({
            "timestamp": (auth_time + timedelta(seconds=i * 2)).isoformat(),
            "event_type": "AUTH_FAILURE",
            "severity": "ERROR",
            "source": "auth-service",
            "message": f"Authentication failed for user 'admin_target_{i % 3}' from IP 192.168.1.10{i}"
        })

    # 4. DB Pool Exhaustion (10 logs in 15s from order-processor)
    db_time = now - timedelta(minutes=5)
    for i in range(10):
        sample_items.append({
            "timestamp": (db_time + timedelta(seconds=i)).isoformat(),
            "event_type": "DB_TIMEOUT",
            "severity": "CRITICAL",
            "source": "order-processor",
            "message": "Connection pool exhausted (active=50, max=50); query execution timed out after 30000ms"
        })

    # 5. Unseen Rare Event Type (1 log from infra-agent)
    sample_items.append({
        "timestamp": (now - timedelta(minutes=2)).isoformat(),
        "event_type": "KERNEL_MEMORY_LEAK_WARN",
        "severity": "WARN",
        "source": "infra-agent",
        "message": "Unusual kernel memory allocation offset detected in node pool k8s-node-04"
    })

    # 6. Malformed Data (3 logs with missing timestamps, invalid JSON, missing fields)
    sample_items.append({
        "event_type": "BACKGROUND_JOB",
        "severity": "INFO",
        "source": "worker-queue",
        "message": "Processed batch job #402 without explicit timestamp header"
    })
    sample_items.append("RAW_UNSTRUCTURED_LOG_LINE [ERROR] payment-gateway: Invalid socket payload string")

    parsed_dicts = parse_ingest_payload(sample_items)

    db_logs = []
    malformed_count = 0

    for item in parsed_dicts:
        if item.get("is_malformed"):
            malformed_count += 1

        db_log = Log(
            timestamp=item["timestamp"],
            timestamp_provenance=item["timestamp_provenance"],
            event_type=item["event_type"],
            severity=item["severity"],
            source=item["source"],
            message=item["message"],
            raw_data=item["raw_data"],
            is_malformed=item["is_malformed"],
            validation_notes=item.get("validation_notes")
        )
        db_logs.append(db_log)

    db.add_all(db_logs)
    db.commit()

    for log in db_logs:
        db.refresh(log)

    return LogIngestResponse(
        total_received=len(parsed_dicts),
        ingested_count=len(db_logs),
        malformed_count=malformed_count,
        logs=[LogResponse.model_validate(log) for log in db_logs]
    )


@router.get("", response_model=LogPaginatedResponse)
def get_logs(
    page: int = Query(1, ge=1, description="Page number"),
    page_size: int = Query(50, ge=1, le=500, description="Items per page"),
    severity: Optional[str] = Query(None, description="Filter by severity (INFO, WARN, ERROR, CRITICAL, UNKNOWN)"),
    source: Optional[str] = Query(None, description="Filter by log source service"),
    event_type: Optional[str] = Query(None, description="Filter by event type"),
    is_malformed: Optional[bool] = Query(None, description="Filter malformed logs"),
    is_anomalous: Optional[bool] = Query(None, description="Filter logs flagged as anomalies"),
    search: Optional[str] = Query(None, description="Search query string in message, source, or raw_data"),
    db: Session = Depends(get_db)
):
    """
    Get paginated logs with filtering and text search capabilities.
    """
    query = db.query(Log).options(joinedload(Log.anomaly))

    if severity:
        query = query.filter(Log.severity == severity.upper())
    if source:
        query = query.filter(Log.source == source)
    if event_type:
        query = query.filter(Log.event_type == event_type.upper())
    if is_malformed is not None:
        query = query.filter(Log.is_malformed == is_malformed)
    if is_anomalous is not None:
        if is_anomalous:
            query = query.join(Anomaly, Log.id == Anomaly.log_id)
        else:
            query = query.outerjoin(Anomaly, Log.id == Anomaly.log_id).filter(Anomaly.id == None)
    if search:
        search_fmt = f"%{search}%"
        query = query.filter(
            or_(
                Log.message.like(search_fmt),
                Log.source.like(search_fmt),
                Log.raw_data.like(search_fmt),
                Log.event_type.like(search_fmt)
            )
        )

    total = query.count()
    pages = math.ceil(total / page_size) if total > 0 else 1
    offset = (page - 1) * page_size

    logs = query.order_by(desc(Log.timestamp), desc(Log.id)).offset(offset).limit(page_size).all()

    log_responses = [LogResponse.model_validate(log) for log in logs]

    return LogPaginatedResponse(
        total=total,
        page=page,
        page_size=page_size,
        pages=pages,
        logs=log_responses
    )


@router.get("/{log_id}", response_model=LogResponse)
def get_log_by_id(log_id: int, db: Session = Depends(get_db)):
    """
    Get detailed information for a single log entry.
    """
    log = db.query(Log).options(joinedload(Log.anomaly)).filter(Log.id == log_id).first()
    if not log:
        raise HTTPException(status_code=404, detail=f"Log entry with ID {log_id} not found.")

    return LogResponse.model_validate(log)
