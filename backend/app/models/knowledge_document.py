from datetime import datetime, timezone
import uuid
from typing import Optional

from sqlalchemy import (
    Column,
    String,
    Integer,
    DateTime,
    Text,
    Boolean,
    Index,
    ForeignKey,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from app.models.base import Base

class DocumentoBaseConocimiento(Base):
    """Modelo de persistencia para documentos de la base de conocimiento institucional y legal."""

    __tablename__ = "documento_base_conocimiento"

    id_document = Column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
        comment="Identificador único del documento",
    )
    id_organizacion = Column(
        UUID(as_uuid=True),
        ForeignKey("organizacion.id_organizacion", ondelete="RESTRICT"),
        nullable=True,
        index=True,
        comment="ID de la organización propietaria del documento",
    )
    id_marco_normativo = Column(
        UUID(as_uuid=True),
        ForeignKey("marco_normativo.id_marco_normativo", ondelete="RESTRICT"),
        nullable=True,
        index=True,
        comment="ID del marco normativo si aplica a nivel global",
    )
    nombre_archivo = Column(
        String(255),
        nullable=False,
        comment="Nombre original del archivo subido",
    )
    tipo_documento = Column(
        String(50),
        nullable=False,
        default="NORMATIVA_INTERNA",
        comment="Tipo de normativa: NORMATIVA_INTERNA o NORMATIVA_LEGAL_EXTERNA",
    )
    formato = Column(
        String(20),
        nullable=True,
        comment="Extensión del archivo: .txt, .pdf, .docx, .pptx",
    )
    hash_contenido = Column(
        String(64),
        nullable=True,
        comment="SHA-256 del contenido para detectar duplicados",
    )
    department_code = Column(
        String(50),
        nullable=True,
        default="GENERAL",
        comment="Código del área/departamento al que aplica",
    )
    ticket_type = Column(
        String(50),
        nullable=True,
        default="todas",
        comment="Tipo(s) de PQR a los que aplica",
    )
    descripcion = Column(
        Text,
        nullable=True,
        comment="Descripción opcional del documento",
    )
    chunks_generados = Column(
        Integer,
        nullable=False,
        default=0,
        comment="Número de chunks generados al procesar el documento",
    )
    cargado_por = Column(
        UUID(as_uuid=True),
        ForeignKey("usuario_sistema.id_user", ondelete="RESTRICT"),
        nullable=False,
        comment="ID del usuario que subió el documento",
    )
    uploaded_at = Column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
        comment="Fecha y hora de carga del documento",
    )
    activo = Column(
        Boolean,
        nullable=False,
        default=True,
        comment="True=activo, False=desactivado lógicamente sin eliminarlo",
    )
    desactivado_por = Column(
        UUID(as_uuid=True),
        ForeignKey("usuario_sistema.id_user", ondelete="SET NULL"),
        nullable=True,
        comment="ID del usuario que desactivó el documento",
    )
    fecha_desactivacion = Column(
        DateTime(timezone=True),
        nullable=True,
        comment="Fecha y hora de desactivación",
    )

    # Relaciones
    usuario_carga = relationship(
        "UsuarioSistema",
        foreign_keys=[cargado_por],
        lazy="joined",
    )
    usuario_desactivacion = relationship(
        "UsuarioSistema",
        foreign_keys=[desactivado_por],
        lazy="joined",
    )

    __table_args__ = (
        Index("ix_doc_org_archivo", "id_organizacion", "nombre_archivo"),
        Index("ix_doc_org_hash", "id_organizacion", "hash_contenido"),
        Index("ix_doc_org_activo", "id_organizacion", "activo"),
        Index("ix_doc_org_tipo", "id_organizacion", "tipo_documento"),
    )

    # Compatibilidad con accesos previos
    @property
    def id(self):
        return self.id_document

    @property
    def fecha_carga(self):
        return self.uploaded_at

    @property
    def subido_por(self):
        return str(self.cargado_por) if self.cargado_por else None

    def __repr__(self) -> str:
        return (
            f"<DocumentoBaseConocimiento("
            f"id={self.id_document}, "
            f"org='{self.id_organizacion}', "
            f"archivo='{self.nombre_archivo}', "
            f"tipo='{self.tipo_documento}', "
            f"activo={self.activo}"
            f")>"
        )
