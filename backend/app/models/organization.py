from datetime import datetime, timezone
import uuid
from sqlalchemy import Column, String, DateTime, Text, Boolean
from sqlalchemy.dialects.postgresql import UUID, JSONB
from app.models.base import Base

class Organizacion(Base):
    __tablename__ = "organizacion"

    id_organizacion = Column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    nombre_organizacion = Column(Text, nullable=False)
    segmento_industria = Column(Text, nullable=True)
    id_formulario = Column(Text, nullable=True)
    estado_vinculo_formulario = Column(
        Text, nullable=False, default="PENDIENTE"
    )
    entidades_regulatorias = Column(JSONB, nullable=True, default=list)
    entidad_regulatoria = Column(Text, nullable=True)
    api_key = Column(Text, unique=True, nullable=True, index=True)
    envio_automatico_email = Column(
        Boolean, nullable=False, default=True
    )
    fecha_creacion = Column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
    )
