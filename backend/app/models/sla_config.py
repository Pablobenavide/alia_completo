from datetime import datetime, timezone
import uuid
from sqlalchemy import Column, Integer, DateTime, Text, ForeignKey, UniqueConstraint
from sqlalchemy.dialects.postgresql import UUID
from app.models.base import Base


class SLAConfig(Base):
    __tablename__ = "sla_config"

    id_config = Column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    id_organizacion = Column(
        UUID(as_uuid=True),
        ForeignKey("organizacion.id_organizacion", ondelete="RESTRICT"),
        nullable=False,
    )
    ticket_type = Column(Text, nullable=False)
    dias_limite = Column(Integer, nullable=False)
    actualizado_por = Column(
        UUID(as_uuid=True),
        ForeignKey("usuario_sistema.id_user", ondelete="RESTRICT"),
        nullable=False,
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
            "ticket_type",
            name="uq_sla_por_tipo_y_organizacion",
        ),
    )


class SLAConfigHistory(Base):
    __tablename__ = "sla_config_history"

    id_historial = Column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    id_organizacion = Column(
        UUID(as_uuid=True),
        ForeignKey("organizacion.id_organizacion", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    ticket_type = Column(Text, nullable=False)
    dias_anterior = Column(Integer, nullable=True)
    dias_nuevo = Column(Integer, nullable=False)
    modificado_por = Column(
        UUID(as_uuid=True),
        ForeignKey("usuario_sistema.id_user", ondelete="RESTRICT"),
        nullable=False,
    )
    created_at = Column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
    )
