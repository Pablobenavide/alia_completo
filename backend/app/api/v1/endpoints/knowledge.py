from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form
from pydantic import BaseModel, Field
from typing import Optional, Any
from pathlib import Path
from urllib.parse import unquote

from app.api.v1.endpoints.auth import require_roles
from app.modules.knowledge.regulatory.batch_loader import BatchLoader
from app.modules.knowledge.document_manager import (
    DocumentManager,
    ResultadoCargaDocumento,
    FORMATOS_SOPORTADOS,
    normalizar_tipo_documento,
)
from app.modules.security.dependencies import (
    exigir_misma_organizacion,
    exigir_rol,
    obtener_usuario_actual,
)
from app.modules.security.roles import Rol

router = APIRouter(prefix="/knowledge", tags=["Base de Conocimiento"])

class MarcoNormativoResponse(BaseModel):
    status: str
    pipeline: Optional[dict] = None
    storage: Optional[dict] = None

class CambiarEstadoDocumentoRequest(BaseModel):
    activo: bool = Field(..., description="True para activar el documento, False para desactivarlo")

@router.post(
    "/marco-normativo/cargar",
    response_model=MarcoNormativoResponse,
    dependencies=[Depends(require_roles(Rol.MAESTRO))],
)
async def cargar_marco_normativo(
    force_reload: bool = False,
    usuario: dict = Depends(obtener_usuario_actual),
):
    exigir_rol(usuario, "MAESTRO")

    try:
        loader = BatchLoader()
        result = loader.load_full_marco_pipeline(force_reload=force_reload)
        return {"status": "success", **result}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# Extensiones soportadas (informativo para el frontend)
EXTENSIONES_PERMITIDAS = {ext.lstrip(".") for ext in FORMATOS_SOPORTADOS}

@router.post(
    "/organizacion/documento/cargar",
)
async def cargar_documento_interno(
    file: UploadFile = File(...),
    tipo_documento: Optional[str] = Form("NORMATIVA_INTERNA"),
    department_code: Optional[str] = Form("GENERAL"),
    ticket_type: Optional[str] = Form("todas"),
    id_organizacion: str = Form(
        ..., description="Organización asociada al usuario autenticado"
    ),
    descripcion: Optional[str] = Form(
        None, description="Descripción opcional del documento"
    ),
    usuario: dict = Depends(obtener_usuario_actual),
):
    # Criterio de aceptación 1: Solo el rol MAESTRO de esa organización puede cargar
    exigir_rol(usuario, "MAESTRO")
    exigir_misma_organizacion(id_organizacion, usuario)

    # 1. Validar formato
    nombre_archivo = file.filename or "sin_nombre"
    extension = Path(nombre_archivo).suffix.lower()

    if extension not in FORMATOS_SOPORTADOS:
        raise HTTPException(
            status_code=400,
            detail=(
                f"Formato '{extension}' no soportado. "
                f"Formatos aceptados: {', '.join(sorted(FORMATOS_SOPORTADOS))}"
            ),
        )

    try:
        # 2. Leer el contenido del archivo
        contenido_bytes = await file.read()

        if not contenido_bytes:
            raise HTTPException(status_code=400, detail="El archivo está vacío.")

        # 3. Disparar el pipeline de indexación e ingestión (HU-05 / HU-06)
        manager = DocumentManager()
        resultado = manager.cargar_desde_bytes(
            contenido_bytes=contenido_bytes,
            nombre_archivo=nombre_archivo,
            id_organizacion=str(usuario["id_organizacion"]),
            department_code=department_code,
            ticket_type=ticket_type,
            descripcion=descripcion,
            tipo_documento=tipo_documento,
            cargado_por=str(usuario["id_user"]),
            cargado_por_nombre=usuario.get("full_name"),
        )

        return {
            "status": "success",
            "message": resultado.mensaje,
            "details": {
                "nombre_archivo": resultado.nombre_archivo,
                "tipo_documento": resultado.tipo_documento,
                "formato": resultado.formato,
                "chunks_generados": resultado.chunks_generados,
                "chunks_almacenados": resultado.chunks_almacenados,
                "total_en_coleccion": resultado.total_en_coleccion,
                "hash_contenido": resultado.hash_contenido,
                "cargado_por": resultado.cargado_por,
                "fecha_carga": resultado.fecha_carga,
            },
        }

    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except ImportError as e:
        raise HTTPException(
            status_code=500,
            detail=(
                f"Dependencia faltante para procesar '{extension}': {str(e)}. "
                f"Instale el paquete correspondiente."
            ),
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.patch("/organizacion/{id_organizacion}/documento/{nombre_archivo:path}/estado")
async def cambiar_estado_documento(
    id_organizacion: str,
    nombre_archivo: str,
    request: CambiarEstadoDocumentoRequest,
    usuario: dict = Depends(obtener_usuario_actual),
):
    """HU-17: Permite activar o desactivar un documento sin eliminarlo."""
    exigir_rol(usuario, "MAESTRO")
    exigir_misma_organizacion(id_organizacion, usuario)

    try:
        nombre_limpio = unquote(nombre_archivo)
        manager = DocumentManager()
        resultado = manager.cambiar_estado_documento(
            id_organizacion=str(usuario["id_organizacion"]),
            nombre_archivo=nombre_limpio,
            activo=request.activo,
            usuario_id=str(usuario["id_user"]),
            usuario_nombre=usuario.get("full_name"),
        )
        return resultado
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.put("/organizacion/{id_organizacion}/documento/{nombre_archivo:path}/desactivar")
async def desactivar_documento(
    id_organizacion: str,
    nombre_archivo: str,
    usuario: dict = Depends(obtener_usuario_actual),
):
    """Atajo PUT para desactivar un documento."""
    exigir_rol(usuario, "MAESTRO")
    exigir_misma_organizacion(id_organizacion, usuario)

    try:
        nombre_limpio = unquote(nombre_archivo)
        manager = DocumentManager()
        resultado = manager.cambiar_estado_documento(
            id_organizacion=str(usuario["id_organizacion"]),
            nombre_archivo=nombre_limpio,
            activo=False,
            usuario_id=str(usuario["id_user"]),
            usuario_nombre=usuario.get("full_name"),
        )
        return resultado
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.put("/organizacion/{id_organizacion}/documento/{nombre_archivo:path}/activar")
async def activar_documento(
    id_organizacion: str,
    nombre_archivo: str,
    usuario: dict = Depends(obtener_usuario_actual),
):
    """Atajo PUT para activar un documento."""
    exigir_rol(usuario, "MAESTRO")
    exigir_misma_organizacion(id_organizacion, usuario)

    try:
        nombre_limpio = unquote(nombre_archivo)
        manager = DocumentManager()
        resultado = manager.cambiar_estado_documento(
            id_organizacion=str(usuario["id_organizacion"]),
            nombre_archivo=nombre_limpio,
            activo=True,
            usuario_id=str(usuario["id_user"]),
            usuario_nombre=usuario.get("full_name"),
        )
        return resultado
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/organizacion/{id_organizacion}/documentos")
async def listar_documentos_organizacion(
    id_organizacion: str,
    usuario: dict = Depends(obtener_usuario_actual),
):
    # Criterio de aceptación 2: Un documento cargado por una organización nunca es visible por otra
    exigir_misma_organizacion(id_organizacion, usuario)
    try:
        manager = DocumentManager()
        documentos = manager.listar_documentos(str(usuario["id_organizacion"]))
        return {
            "status": "success",
            "id_organizacion": str(usuario["id_organizacion"]),
            "total_documentos": len(documentos),
            "documentos": documentos,
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.delete(
    "/organizacion/{id_organizacion}/documento/{nombre_archivo:path}",
)
async def eliminar_documento_organizacion(
    id_organizacion: str,
    nombre_archivo: str,
    usuario: dict = Depends(obtener_usuario_actual),
):
    exigir_rol(usuario, "MAESTRO")
    exigir_misma_organizacion(id_organizacion, usuario)
    try:
        nombre_limpio = unquote(nombre_archivo)
        manager = DocumentManager()
        resultado = manager.eliminar_documento(
            str(usuario["id_organizacion"]), nombre_limpio
        )

        if resultado["status"] == "error":
            raise HTTPException(status_code=404, detail=resultado["mensaje"])

        return resultado
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/organizacion/{id_organizacion}/estadisticas")
async def obtener_estadisticas_organizacion(
    id_organizacion: str,
    usuario: dict = Depends(obtener_usuario_actual),
):
    exigir_misma_organizacion(id_organizacion, usuario)

    try:
        manager = DocumentManager()
        stats = manager.obtener_estadisticas(str(usuario["id_organizacion"]))
        return {"status": "success", **stats}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/formatos-soportados")
async def obtener_formatos_soportados(
    usuario: dict = Depends(obtener_usuario_actual),
):
    return {
        "formatos": sorted(FORMATOS_SOPORTADOS),
        "descripcion": {
            ".txt": "Archivo de texto plano",
            ".pdf": "Documento PDF",
            ".docx": "Documento Word",
            ".pptx": "Presentación PowerPoint",
        },
    }
