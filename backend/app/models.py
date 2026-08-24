from datetime import datetime, timezone
from sqlalchemy import Column, Integer, String, Text, Float, Boolean, DateTime, ForeignKey
from sqlalchemy.orm import relationship
from app.database import Base

class Log(Base):
    __tablename__ = "logs"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    timestamp = Column(DateTime, index=True, nullable=False)
    timestamp_provenance = Column(String(20), default="ORIGINAL", nullable=False)  # "ORIGINAL" or "INFERRED"
    event_type = Column(String(50), index=True, nullable=False)
    severity = Column(String(20), index=True, nullable=False)  # "INFO", "WARN", "ERROR", "CRITICAL", "UNKNOWN"
    source = Column(String(100), index=True, nullable=False)
    message = Column(Text, nullable=False)
    raw_data = Column(Text, nullable=False)  # Untouched original payload/string
    is_malformed = Column(Boolean, default=False, nullable=False, index=True)
    validation_notes = Column(Text, nullable=True)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    anomaly = relationship("Anomaly", back_populates="log", uselist=False, cascade="all, delete-orphan")


class Anomaly(Base):
    __tablename__ = "anomalies"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    log_id = Column(Integer, ForeignKey("logs.id", ondelete="CASCADE"), unique=True, nullable=False, index=True)
    anomaly_score = Column(Float, nullable=False)
    flagged_reason = Column(Text, nullable=False)
    detection_methods = Column(Text, nullable=False)  # JSON string array, e.g. '["Frequency_Spike", "ZScore"]'
    contributing_signals = Column(Text, nullable=False)  # JSON object string with signal breakdowns
    ai_explanation = Column(Text, nullable=True)
    ai_root_cause = Column(Text, nullable=True)
    ai_recommended_steps = Column(Text, nullable=True)
    ai_status = Column(String(20), default="PENDING", nullable=False)  # "PENDING", "COMPLETED", "FAILED", "MOCKED"
    ai_error_message = Column(Text, nullable=True)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    log = relationship("Log", back_populates="anomaly")
