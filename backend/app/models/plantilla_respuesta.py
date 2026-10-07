from datetime import datetime, timezone
from sqlalchemy import (
    Column,
    String,
    Integer,
    DateTime,
    Text,
    Boolean,
    Index,
)
from app.models.documento_base_conocimiento import Base

class PlantillaRespuesta(Base):

    __tablename__ = "plantillas_respuesta"

    id = Column(Integer, primary_key=True, autoincrement=True)
    id_organizacion = Column(
        String(100), nullable=False, index=True,
        comment="ID de la organización propietaria de la plantilla",
    )
    nombre = Column(
        String(255), nullable=False,
        comment="Nombre de la plantilla (ej: Carta Procedente)",
    )
    tipo_resolucion = Column(
        String(50), nullable=False,
        comment="Tipo de resolución (procedente, no_procedente o parcial)",
    )
    contenido = Column(
        Text, nullable=False,
        comment="Contenido de la plantilla con marcadores (ej: {{numero_ticket}}, [[RESUMEN_RECLAMACION]])",
    )
    activa = Column(
        Boolean, nullable=False, default=True,
        comment="Indica si la plantilla está activa para ser usada",
    )
    fecha_creacion = Column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
    )
    fecha_actualizacion = Column(
        DateTime(timezone=True),
        nullable=True,
        onupdate=lambda: datetime.now(timezone.utc),
    )

    __table_args__ = (
        Index("ix_plantilla_org_tipo", "id_organizacion", "tipo_resolucion"),
    )

    def __repr__(self) -> str:
        return f"<PlantillaRespuesta(id={self.id}, org='{self.id_organizacion}', tipo='{self.tipo_resolucion}')>"
