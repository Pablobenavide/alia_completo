from typing import List, Optional
from uuid import UUID
from pydantic import BaseModel, Field, EmailStr

class RegistroMaestroRequest(BaseModel):
    nombre_organizacion: str = Field(
        ...,
        min_length=2,
        max_length=255,
        description="Nombre de la nueva organización o empresa",
    )
    segmento_industria: Optional[str] = Field(
        None,
        max_length=100,
        description="Segmento o sector de la organización (ej: Educación, Industria y Comercio)",
    )
    full_name: str = Field(
        ...,
        min_length=1,
        max_length=200,
        description="Nombre completo del usuario maestro",
    )
    email: str = Field(
        ...,
        min_length=3,
        max_length=320,
        description="Correo electrónico institucional del usuario maestro",
    )
    password: str = Field(
        ...,
        min_length=8,
        max_length=1024,
        description="Contraseña segura para el usuario maestro (mínimo 8 caracteres)",
    )

class OrganizacionResponse(BaseModel):
    id_organizacion: UUID | str
    nombre_organizacion: str
    segmento_industria: Optional[str] = None
    estado_vinculo_formulario: str = "PENDIENTE"
    entidades_regulatorias: List[str] = Field(default_factory=list)
    entidad_regulatoria: Optional[str] = None
    api_key: Optional[str] = None
    envio_automatico_email: bool = True
    fecha_creacion: Optional[str] = None

class ApiKeyResponse(BaseModel):
    status: str = "success"
    message: str = "Clave de acceso obtenida exitosamente"
    api_key: str
    id_organizacion: str

class RegistroMaestroResponse(BaseModel):
    status: str = "success"
    message: str
    organizacion: dict
    usuario: dict
    tokens: Optional[dict] = None

class ActualizarMarcoRegulatorioRequest(BaseModel):
    entidades: List[str] = Field(
        default_factory=list,
        description="Lista de entidades de vigilancia del marco regulatorio (ej: Superintendencia de Industria y Comercio)",
    )
    entidad_regulatoria: Optional[str] = Field(
        None,
        description="Entidad regulatoria principal de la organización",
    )

class MarcoRegulatorioResponse(BaseModel):
    status: str = "success"
    message: str = "Operación exitosa"
    entidades: List[str] = Field(default_factory=list)
    entidades_regulatorias: List[str] = Field(default_factory=list)
    entidad_regulatoria: Optional[str] = None

class AreaCreateRequest(BaseModel):
    codigo: str = Field(
        ...,
        min_length=2,
        max_length=50,
        description="Código único identificador del área/departamento (ej: FACTURACION, GARANTIAS)",
    )
    nombre: str = Field(
        ...,
        min_length=2,
        max_length=150,
        description="Nombre descriptivo del área (ej: Facturación y Cartera, Atención al Cliente)",
    )
    descripcion: Optional[str] = Field(
        None,
        max_length=500,
        description="Descripción opcional de las funciones y alcance del área",
    )

class AreaResponse(BaseModel):
    id_area: str
    id_organizacion: str
    codigo: str
    nombre: str
    descripcion: Optional[str] = None
    activo: bool = True
    fecha_creacion: Optional[str] = None

class ConfiguracionEnvioEmailRequest(BaseModel):
    envio_automatico_email: bool = Field(
        ...,
        description="Indica si se envían respuestas aprobadas automáticamente al correo del usuario",
    )

class ConfiguracionEnvioEmailResponse(BaseModel):
    status: str = "success"
    message: str = "Configuración de envío automático de correo actualizada exitosamente"
    id_organizacion: str
    envio_automatico_email: bool
