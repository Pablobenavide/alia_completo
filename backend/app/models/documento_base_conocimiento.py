from datetime import datetime, timezone
from typing import Optional

from sqlalchemy import (
    Column,
    String,
    Integer,
    DateTime,
    Text,
    Index,
)
from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    pass


class DocumentoBaseConocimiento(Base):
    
    __tablename__ = "documentos_base_conocimiento"

    id = Column(Integer, primary_key=True, autoincrement=True)
    id_organizacion = Column(
        String(100), nullable=False, index=True,
        comment="ID de la organización propietaria del documento",
    )
    nombre_archivo = Column(
        String(255), nullable=False,
        comment="Nombre original del archivo subido",
    )
    formato = Column(
        String(10), nullable=False,
        comment="Extensión del archivo: .txt, .pdf, .docx, .pptx",
    )
    hash_contenido = Column(
        String(64), nullable=False,
        comment="SHA-256 del contenido para detectar duplicados",
    )
    department_code = Column(
        String(20), nullable=False,
        comment="Código del área/departamento al que aplica",
    )
    ticket_type = Column(
        String(50), nullable=False,
        comment="Tipo(s) de PQR a los que aplica",
    )
    descripcion = Column(
        Text, nullable=True,
        comment="Descripción opcional del documento",
    )
    chunks_generados = Column(
        Integer, nullable=False, default=0,
        comment="Número de chunks generados al procesar el documento",
    )
    subido_por = Column(
        String(100), nullable=True,
        comment="ID del usuario que subió el documento",
    )
    fecha_carga = Column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
        comment="Fecha y hora de carga del documento",
    )
    fecha_actualizacion = Column(
        DateTime(timezone=True),
        nullable=True,
        onupdate=lambda: datetime.now(timezone.utc),
        comment="Fecha de última actualización",
    )
    activo = Column(
        String(1), nullable=False, default="S",
        comment="S=activo, N=eliminado lógicamente",
    )

    # Índices compuestos para consultas frecuentes
    __table_args__ = (
        Index(
            "ix_doc_org_archivo",
            "id_organizacion",
            "nombre_archivo",
        ),
        Index(
            "ix_doc_org_hash",
            "id_organizacion",
            "hash_contenido",
        ),
    )

    def __repr__(self) -> str:
        return (
            f"<DocumentoBaseConocimiento("
            f"id={self.id}, "
            f"org='{self.id_organizacion}', "
            f"archivo='{self.nombre_archivo}', "
            f"chunks={self.chunks_generados}"
            f")>"
        )
