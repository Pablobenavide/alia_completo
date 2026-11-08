from datetime import datetime, timezone
import uuid
from sqlalchemy import Column, String, DateTime, Text, Index
from sqlalchemy.dialects.postgresql import UUID, JSONB
from app.models.base import Base

class ProcessedExternalEvent(Base):
    __tablename__ = "processed_external_events"

    event_id = Column(UUID(as_uuid=True), primary_key=True)
    event_type = Column(Text, nullable=False)
    ticket_id = Column(UUID(as_uuid=True), nullable=True)
    tracking_number = Column(Text, nullable=True)
    id_organizacion = Column(UUID(as_uuid=True), nullable=True)
    status = Column(Text, nullable=False, default="PROCESSED")
    processed_at = Column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
    )
    payload = Column(JSONB, nullable=True)

    __table_args__ = (
        Index("idx_processed_events_tracking", "tracking_number"),
        Index("idx_processed_events_org", "id_organizacion"),
    )
