import json
from datetime import datetime
from typing import List, Optional, Any, Dict, Union
from pydantic import BaseModel, ConfigDict, Field, field_validator

class LogBase(BaseModel):
    timestamp: datetime
    timestamp_provenance: str = "ORIGINAL"
    event_type: str
    severity: str
    source: str
    message: str
    raw_data: str
    is_malformed: bool = False
    validation_notes: Optional[str] = None

class LogCreateInput(BaseModel):
    timestamp: Optional[Union[str, datetime]] = None
    event_type: Optional[str] = None
    severity: Optional[str] = None
    source: Optional[str] = None
    message: Optional[str] = None
    raw_data: Optional[str] = None

    model_config = ConfigDict(extra="allow")

class AnomalyResponse(BaseModel):
    id: int
    log_id: int
    anomaly_score: float
    flagged_reason: str
    detection_methods: List[str]
    contributing_signals: Dict[str, float]
    ai_explanation: Optional[str] = None
    ai_root_cause: Optional[str] = None
    ai_recommended_steps: Optional[str] = None
    ai_status: str
    ai_error_message: Optional[str] = None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)

    @field_validator("detection_methods", mode="before")
    @classmethod
    def parse_detection_methods(cls, v: Any) -> List[str]:
        if isinstance(v, str):
            try:
                return json.loads(v)
            except Exception:
                return []
        return v or []

    @field_validator("contributing_signals", mode="before")
    @classmethod
    def parse_contributing_signals(cls, v: Any) -> Dict[str, float]:
        if isinstance(v, str):
            try:
                return json.loads(v)
            except Exception:
                return {}
        return v or {}

class LogResponse(BaseModel):
    id: int
    timestamp: datetime
    timestamp_provenance: str
    event_type: str
    severity: str
    source: str
    message: str
    raw_data: str
    is_malformed: bool
    validation_notes: Optional[str] = None
    created_at: datetime
    anomaly: Optional[AnomalyResponse] = None

    model_config = ConfigDict(from_attributes=True)

class LogPaginatedResponse(BaseModel):
    total: int
    page: int
    page_size: int
    pages: int
    logs: List[LogResponse]

class LogIngestRequest(BaseModel):
    logs: Optional[Union[List[Dict[str, Any]], Dict[str, Any], str]] = None

class LogIngestResponse(BaseModel):
    total_received: int
    ingested_count: int
    malformed_count: int
    logs: List[LogResponse]

class CSVIngestResponse(BaseModel):
    filename: str
    total_received: int
    ingested_count: int
    malformed_count: int
    sources_count: int
    time_range: Optional[Dict[str, str]] = None
    logs: List[LogResponse]

class DetectionResponse(BaseModel):
    status: str
    message: str
    scanned_count: int
    anomalies_detected: int

class AnomalyStatsResponse(BaseModel):
    total_logs: int
    malformed_logs: int
    total_anomalies: int
    critical_anomalies: int
    avg_anomaly_score: float
    severity_counts: Dict[str, int] = {}
    top_sources: List[Dict[str, Any]] = []

class AnomalyDetailResponse(AnomalyResponse):
    log: Optional[LogResponse] = None
    context_logs: Optional[List[LogResponse]] = None

class AnomalyPaginatedResponse(BaseModel):
    total: int
    page: int
    page_size: int
    pages: int
    anomalies: List[AnomalyDetailResponse]
