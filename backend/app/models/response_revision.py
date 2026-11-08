from datetime import datetime, timezone
import uuid
from sqlalchemy import Column, DateTime, Text, ForeignKey
from sqlalchemy.dialects.postgresql import UUID
from app.models.base import Base

class ResponseRevision(Base):
    __tablename__ = "response_revision"

    id_revision = Column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    id_response = Column(
        UUID(as_uuid=True),
        ForeignKey("response_draft.id_response", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    id_pqr = Column(
        UUID(as_uuid=True),
        ForeignKey("pqr_request.id_pqr", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    edited_by = Column(
        UUID(as_uuid=True),
        ForeignKey("usuario_sistema.id_user", ondelete="RESTRICT"),
        nullable=False,
    )
    revision_type = Column(Text, nullable=False)  # 'EDIT', 'APPROVED'
    response_text = Column(Text, nullable=False)
    original_text = Column(Text, nullable=True)
    final_text = Column(Text, nullable=True)
    created_at = Column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
    )
