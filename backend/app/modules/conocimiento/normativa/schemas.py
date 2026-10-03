from typing import List, Optional
from pydantic import BaseModel, Field, field_validator

from app.modules.conocimiento.normativa.constants import (
    DEPARTMENT_CODES,
    TICKET_TYPES,
    DOCUMENT_TYPES,
    NORMA_TYPES,
    REQUIRED_METADATA_FIELDS,
)


class DocumentMetadata(BaseModel):


    archivo: str = Field(
        ...,
        description="Nombre del archivo en la carpeta corpus_sic/",
    )
    tipo_documento: str = Field(
        ...,
        description="'legal_externo' para normativa SIC, 'interno' para docs de la organización",
    )
    department_code: str = Field(
        ...,
        description="Código del departamento/delegatura SIC (ej: 'SIC-PC')",
    )
    ticket_type: List[str] = Field(
        ...,
        description="Tipos de PQR a los que aplica esta norma",
    )
    document_source: str = Field(
        ...,
        description="Referencia oficial de la norma (ej: 'Ley 1480 de 2011')",
    )
    norma_tipo: str = Field(
        ...,
        description="Tipo de instrumento jurídico: ley, decreto, resolución, circular",
    )
    norma_numero: str = Field(
        ...,
        description="Número de la norma",
    )
    norma_anio: int = Field(
        ...,
        description="Año de expedición de la norma",
    )
    temas: List[str] = Field(
        default_factory=list,
        description="Temas cubiertos por esta norma (para búsqueda semántica)",
    )


    @field_validator("tipo_documento")
    @classmethod
    def validate_tipo_documento(cls, v: str) -> str:
        if v not in DOCUMENT_TYPES:
            raise ValueError(
                f"tipo_documento '{v}' no válido. Opciones: {list(DOCUMENT_TYPES.keys())}"
            )
        return v

    @field_validator("department_code")
    @classmethod
    def validate_department_code(cls, v: str) -> str:
        if v not in DEPARTMENT_CODES:
            raise ValueError(
                f"department_code '{v}' no válido. Opciones: {list(DEPARTMENT_CODES.keys())}"
            )
        return v

    @field_validator("ticket_type")
    @classmethod
    def validate_ticket_types(cls, v: List[str]) -> List[str]:
        for ticket in v:
            if ticket not in TICKET_TYPES:
                raise ValueError(
                    f"ticket_type '{ticket}' no válido. Opciones: {list(TICKET_TYPES.keys())}"
                )
        return v

    @field_validator("norma_tipo")
    @classmethod
    def validate_norma_tipo(cls, v: str) -> str:
        if v not in NORMA_TYPES:
            raise ValueError(
                f"norma_tipo '{v}' no válido. Opciones: {list(NORMA_TYPES.keys())}"
            )
        return v


class ManifestSchema(BaseModel):

    id_marco_normativo: str = Field(
        ...,
        description="UUID o identificador único del marco normativo completo",
    )
    descripcion: str = Field(
        ...,
        description="Descripción legible del marco normativo",
    )
    documentos: List[DocumentMetadata] = Field(
        ...,
        description="Lista de documentos del corpus con sus metadatos",
    )


class ChunkMetadata(BaseModel):

    id_marco_normativo: str = Field(
        ...,
        description="ID del marco normativo al que pertenece este chunk",
    )
    tipo_documento: str = Field(
        ...,
        description="Tipo de documento: 'legal_externo' o 'interno'",
    )
    department_code: str = Field(
        ...,
        description="Código del departamento SIC",
    )
    ticket_type: str = Field(
        ...,
        description="Tipos de PQR aplicables (serializado como string separado por comas)",
    )
    document_source: str = Field(
        ...,
        description="Fuente/referencia oficial del documento",
    )
    norma_tipo: Optional[str] = Field(
        default=None,
        description="Tipo de norma legal",
    )
    norma_numero: Optional[str] = Field(
        default=None,
        description="Número de la norma",
    )
    norma_anio: Optional[int] = Field(
        default=None,
        description="Año de expedición",
    )
    temas: Optional[str] = Field(
        default=None,
        description="Temas cubiertos (serializado como string separado por comas)",
    )
    chunk_index: Optional[int] = Field(
        default=None,
        description="Índice del chunk dentro del documento original",
    )
    source_file: Optional[str] = Field(
        default=None,
        description="Nombre del archivo fuente",
    )
