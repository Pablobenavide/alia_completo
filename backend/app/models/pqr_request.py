from datetime import datetime, timezone, date
import uuid
from sqlalchemy import (
    Column,
    String,
    DateTime,
    Date,
    Text,
    ForeignKey,
    UniqueConstraint,
    Index,
)
from sqlalchemy.dialects.postgresql import UUID
from app.models.base import Base

class PQRRequest(Base):
    __tablename__ = "pqr_request"

    id_pqr = Column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    id_organizacion = Column(
        UUID(as_uuid=True),
        ForeignKey("organizacion.id_organizacion", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    tracking_number = Column(Text, nullable=False)
    ticket_type = Column(Text, nullable=False)
    priority = Column(Text, nullable=False, default="MEDIUM")
    department_code = Column(Text, nullable=True)
    due_date = Column(Date, nullable=True)
    original_text = Column(Text, nullable=True)
    client_name = Column(Text, nullable=True)
    client_email = Column(Text, nullable=True)
    external_reference = Column(Text, nullable=True)
    sanitized_text = Column(Text, nullable=True)
    decision_justification = Column(Text, nullable=True)
    created_at = Column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
    )
    updated_at = Column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
    )

    __table_args__ = (
        UniqueConstraint(
            "id_organizacion",
            "tracking_number",
            name="uq_pqr_tracking_por_organizacion",
        ),
    )
