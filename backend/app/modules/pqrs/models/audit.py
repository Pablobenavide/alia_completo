import uuid
from sqlalchemy import Column, String, Text, Integer, Float, DateTime, ForeignKey, Enum as SQLEnum
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
from app.modules.pqrs.core.database import Base
from app.modules.pqrs.models.ticket import Ticket, TicketType, TicketPriority


class AIAudit(Base):
    __tablename__ = "ai_audits"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4, index=True)
    ticket_id = Column(UUID(as_uuid=True), ForeignKey("tickets.id", ondelete="CASCADE"), nullable=False, unique=False, index=True)

    ai_model = Column(String(50), nullable=False)
    provider = Column(String(20), nullable=False)

    original_text = Column(Text, nullable=False)
    sanitized_text = Column(Text, nullable=False)

    decision_justification = Column(Text, nullable=False)

    suggested_type = Column(SQLEnum(TicketType, name="ticket_type_enum", create_type=False), nullable=False)
    suggested_priority = Column(SQLEnum(TicketPriority, name="ticket_priority_enum", create_type=False), nullable=False)
    suggested_area_code = Column(String(50), nullable=False)

    confidence = Column(Float, nullable=True)
    tokens_used = Column(Integer, nullable=True)
    latency_ms = Column(Integer, nullable=True)
    raw_response = Column(JSONB, nullable=True)
    classification_source = Column(String(20), nullable=False, server_default="openai")
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    ticket = relationship("Ticket", back_populates="ai_audit")


class ChangeAudit(Base):
    __tablename__ = "change_audits"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4, index=True)
    ticket_id = Column(UUID(as_uuid=True), ForeignKey("tickets.id", ondelete="CASCADE"), nullable=False, index=True)
    funcionario_id = Column(UUID(as_uuid=True), ForeignKey("funcionarios.id", ondelete="SET NULL"), nullable=True, index=True)

    responsible_user = Column(String(100), nullable=False)
    event_type = Column(String(50), nullable=False)
    modified_field = Column(String(50), nullable=False)
    old_value = Column(Text, nullable=True)
    new_value = Column(Text, nullable=False)
    change_reason = Column(Text, nullable=False)

    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    ticket = relationship("Ticket", back_populates="change_audits")
    funcionario = relationship("Funcionario")