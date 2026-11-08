from datetime import datetime, timezone
import uuid
from sqlalchemy import Column, String, DateTime, Text, Boolean, ForeignKey
from sqlalchemy.dialects.postgresql import UUID, JSONB
from app.models.base import Base

class ResponseDraft(Base):
    __tablename__ = "response_draft"

    id_response = Column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    id_pqr = Column(
        UUID(as_uuid=True),
        ForeignKey("pqr_request.id_pqr", ondelete="RESTRICT"),
        nullable=False,
        unique=True,
    )
    ia_draft_text = Column(Text, nullable=True)
    edited_text = Column(Text, nullable=True)
    final_approved_text = Column(Text, nullable=True)
    was_modified = Column(Boolean, nullable=True)
    estado = Column(
        Text, nullable=False, default="PENDIENTE"
    )
    assigned_to = Column(
        UUID(as_uuid=True),
        ForeignKey("usuario_sistema.id_user", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    reviewed_by_user = Column(
        UUID(as_uuid=True),
        ForeignKey("usuario_sistema.id_user", ondelete="SET NULL"),
        nullable=True,
    )
    fuentes_rag = Column(JSONB, nullable=True)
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
