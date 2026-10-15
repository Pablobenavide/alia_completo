from datetime import datetime, timezone
import uuid
from sqlalchemy import Column, String, DateTime, Text, ForeignKey
from sqlalchemy.dialects.postgresql import UUID
from app.models.base import Base


class AuditLog(Base):
    __tablename__ = "audit_log"

    id_log = Column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    id_pqr = Column(
        UUID(as_uuid=True),
        ForeignKey("pqr_request.id_pqr", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    id_response = Column(
        UUID(as_uuid=True),
        ForeignKey("response_draft.id_response", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    action = Column(Text, nullable=False)
    performed_by = Column(Text, nullable=False)
    timestamp_event = Column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
    )
