from datetime import datetime, timezone
import uuid
from sqlalchemy import Column, String, DateTime, Text, Boolean, ForeignKey
from sqlalchemy.dialects.postgresql import UUID
from app.models.base import Base


class UsuarioSistema(Base):
    __tablename__ = "usuario_sistema"

    id_user = Column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    full_name = Column(Text, nullable=False)
    email = Column(Text, nullable=False, unique=True)
    password_hash = Column(Text, nullable=False)
    role = Column(Text, nullable=False)
    id_organizacion = Column(
        UUID(as_uuid=True),
        ForeignKey("organizacion.id_organizacion", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    supervisor_asignado = Column(
        UUID(as_uuid=True),
        ForeignKey("usuario_sistema.id_user", ondelete="SET NULL"),
        nullable=True,
    )
    activo = Column(Boolean, nullable=False, default=True)
    creado_por = Column(
        UUID(as_uuid=True),
        ForeignKey("usuario_sistema.id_user", ondelete="SET NULL"),
        nullable=True,
    )
    fecha_creacion = Column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
    )
