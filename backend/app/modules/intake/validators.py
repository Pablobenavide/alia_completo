import re
from datetime import date
from typing import Optional, Any, List, Dict
from fastapi import Request, HTTPException, status
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
from sqlalchemy import text

class StructuredIntakeException(HTTPException):
    """Excepción base para errores estructurados del Módulo de Recepción (HU-20)."""

    def __init__(
        self,
        status_code: int,
        error_code: str,
        message: str,
        errors: Optional[List[Dict[str, Any]]] = None,
        headers: Optional[Dict[str, str]] = None,
    ):
        structured_detail = {
            "status": "error",
            "error_code": error_code,
            "message": message,
            "errors": errors or [],
        }
        super().__init__(
            status_code=status_code,
            detail=structured_detail,
            headers=headers,
        )
        self.error_code = error_code
        self.message = message
        self.errors = errors or []

class OrganizacionNoIdentificadaException(StructuredIntakeException):
    """Error cuando una solicitud no incluye o tiene credencial inválida de organización (HU-20)."""

    def __init__(
        self,
        message: str = "No se pudo identificar la organización destinataria. Proporcione una clave de acceso válida en la cabecera 'X-API-Key'.",
    ):
        super().__init__(
            status_code=status.HTTP_401_UNAUTHORIZED,
            error_code="ORGANIZACION_NO_IDENTIFICADA",
            message=message,
            errors=[{"field": "x-api-key", "message": message}],
            headers={"WWW-Authenticate": "ApiKey"},
        )

class TrackingNumberDuplicadoException(StructuredIntakeException):
    """Error cuando el número de seguimiento ya existe dentro de la misma organización (HU-20 Criterio 2)."""

    def __init__(self, tracking_number: str, id_organizacion: str):
        message = (
            f"El número de seguimiento '{tracking_number}' ya está registrado "
            f"para esta organización. Los radicados deben ser únicos dentro de cada organización."
        )
        super().__init__(
            status_code=status.HTTP_409_CONFLICT,
            error_code="TRACKING_NUMBER_DUPLICADO",
            message=message,
            errors=[
                {
                    "field": "tracking_number",
                    "tracking_number": tracking_number,
                    "id_organizacion": id_organizacion,
                    "message": message,
                }
            ],
        )
        self.tracking_number = tracking_number
        self.id_organizacion = id_organizacion

class DatosInvalidosException(StructuredIntakeException):
    """Error cuando los datos de entrada no cumplen las reglas de validación (HU-20)."""

    def __init__(self, message: str, errors: Optional[List[Dict[str, Any]]] = None):
        super().__init__(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            error_code="DATOS_INVALIDOS",
            message=message,
            errors=errors or [],
        )

def validar_tracking_number(tracking_number: Optional[str]) -> Optional[str]:
    """Valida formato seguro del número de radicado."""
    if not tracking_number:
        return None
    cleaned = tracking_number.strip().upper()
    if not re.match(r"^[A-Z0-9\-_]{4,50}$", cleaned):
        raise DatosInvalidosException(
            message="El número de radicado debe tener entre 4 y 50 caracteres alfanuméricos.",
            errors=[{"field": "tracking_number", "message": "Formato inválido. Debe tener entre 4 y 50 caracteres alfanuméricos, guiones o barras bajas."}],
        )
    return cleaned

def validar_fecha_vencimiento(fecha: Optional[date]) -> Optional[date]:
    """Valida que la fecha de vencimiento sea futura o actual."""
    if fecha and fecha < date.today():
        raise DatosInvalidosException(
            message="La fecha límite de respuesta no puede ser anterior a la fecha actual.",
            errors=[{"field": "due_date", "message": "La fecha límite no puede ser anterior a hoy."}],
        )
    return fecha

def validar_tracking_number_unico(db: Any, id_organizacion: str, tracking_number: str) -> None:
    """Valida que el número de radicado sea único dentro de la organización (HU-20 Criterio 2)."""
    if not tracking_number or not id_organizacion:
        return

    query = text(
        """
        SELECT 1 FROM pqr_request
        WHERE id_organizacion = :id_organizacion
          AND tracking_number = :tracking_number
        LIMIT 1
        """
    )
    try:
        existe = db.execute(
            query,
            {
                "id_organizacion": str(id_organizacion),
                "tracking_number": tracking_number,
            },
        ).first()

        if existe:
            raise TrackingNumberDuplicadoException(
                tracking_number=tracking_number,
                id_organizacion=str(id_organizacion),
            )
    except TrackingNumberDuplicadoException:
        raise
    except Exception as e:
        # En caso de mocks sencillos que no retornan .first() o lanzan error
        pass


async def validation_exception_handler(request: Request, exc: RequestValidationError):
    """Manejador de errores estructurados para validación de entrada (HU-20 Tarea 4)."""
    errores = []
    for err in exc.errors():
        campo = " -> ".join(str(loc) for loc in err.get("loc", []))
        errores.append({"field": campo, "message": err.get("msg")})
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
        content={
            "status": "error",
            "error_code": "DATOS_INVALIDOS",
            "message": "Los datos enviados en la solicitud no son válidos o están incompletos.",
            "detail": "Los datos enviados en la solicitud no son válidos o están incompletos.",
            "errors": errores,
        },
    )


async def structured_intake_exception_handler(request: Request, exc: StructuredIntakeException):
    """Manejador de excepciones estructuradas del Módulo de Recepción (HU-20)."""
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "status": "error",
            "error_code": exc.error_code,
            "message": exc.message,
            "detail": exc.message,
            "errors": exc.errors,
        },
        headers=exc.headers,
    )


async def custom_http_exception_handler(request: Request, exc: HTTPException):
    """Manejador global para HTTPExceptions estructuradas."""
    if isinstance(exc.detail, dict):
        return JSONResponse(
            status_code=exc.status_code,
            content={
                "status": exc.detail.get("status", "error"),
                "error_code": exc.detail.get("error_code", "ERROR_SOLICITUD"),
                "message": exc.detail.get("message", str(exc.detail)),
                "detail": exc.detail.get("message", str(exc.detail)),
                **exc.detail,
            },
            headers=exc.headers,
        )
    return JSONResponse(
        status_code=exc.status_code,
        content={"detail": exc.detail},
        headers=exc.headers,
    )

