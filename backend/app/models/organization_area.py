from datetime import datetime, timezone
import uuid
from sqlalchemy import Column, DateTime, ForeignKey, Text, Boolean
from sqlalchemy.dialects.postgresql import UUID
from app.models.base import Base


class OrganizacionArea(Base):
    __tablename__ = "organizacion_area"

    id_area = Column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    id_organizacion = Column(
        UUID(as_uuid=True),
        ForeignKey("organizacion.id_organizacion", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    codigo = Column(Text, nullable=False)
    nombre = Column(Text, nullable=False)
    descripcion = Column(Text, nullable=True)
    activo = Column(Boolean, nullable=False, default=True)
    fecha_creacion = Column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
    )
