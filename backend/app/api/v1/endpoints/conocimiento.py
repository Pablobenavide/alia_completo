from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form, BackgroundTasks
from pydantic import BaseModel
from typing import Optional, Any
import shutil
import tempfile
from pathlib import Path
import os
import uuid

from app.api.v1.endpoints.auth import (
    UsuarioActual,
    get_current_user,
    require_roles,
    validar_organizacion,
)
from app.modules.conocimiento.normativa.batch_loader import BatchLoader
from app.modules.conocimiento.document_manager import (
    DocumentManager,
    ResultadoCargaDocumento,
    FORMATOS_SOPORTADOS,
)
from app.modules.seguridad.roles import Rol

router = APIRouter(prefix="/conocimiento", tags=["Base de Conocimiento"])


class MarcoNormativoResponse(BaseModel):
    status: str
    pipeline: Optional[dict] = None
    storage: Optional[dict] = None


@router.post(
    "/marco-normativo/cargar",
    response_model=MarcoNormativoResponse,
    dependencies=[Depends(require_roles(Rol.MAESTRO))],
)
async def cargar_marco_normativo(
    force_reload: bool = False,

):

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
    department_code: str = Form(...),
    ticket_type: str = Form(...),
    id_organizacion: Optional[str] = Form(None),
    descripcion: Optional[str] = Form(
        None, description="Descripción opcional del documento"
    ),
    usuario: UsuarioActual = Depends(require_roles(Rol.MAESTRO)),
):
    if id_organizacion is not None:
        validar_organizacion(usuario, id_organizacion)
    id_organizacion = usuario.id_organizacion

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

        # 3. Procesar usando el DocumentManager
        manager = DocumentManager()
        resultado = manager.cargar_desde_bytes(
            contenido_bytes=contenido_bytes,
            nombre_archivo=nombre_archivo,
            id_organizacion=id_organizacion,
            department_code=department_code,
            ticket_type=ticket_type,
            descripcion=descripcion,
        )

        return {
            "status": "success",
            "message": resultado.mensaje,
            "details": {
                "nombre_archivo": resultado.nombre_archivo,
                "formato": resultado.formato,
                "chunks_generados": resultado.chunks_generados,
                "chunks_almacenados": resultado.chunks_almacenados,
                "total_en_coleccion": resultado.total_en_coleccion,
                "hash_contenido": resultado.hash_contenido,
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


@router.get("/organizacion/{id_organizacion}/documentos")
async def listar_documentos_organizacion(
    id_organizacion: str,
    usuario: UsuarioActual = Depends(require_roles(Rol.MAESTRO)),
):
    validar_organizacion(usuario, id_organizacion)
    try:
        manager = DocumentManager()
        documentos = manager.listar_documentos(id_organizacion)
        return {
            "status": "success",
            "id_organizacion": id_organizacion,
            "total_documentos": len(documentos),
            "documentos": documentos,
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.delete(
    "/organizacion/{id_organizacion}/documento/{nombre_archivo}",
)
async def eliminar_documento_organizacion(
    id_organizacion: str,
    nombre_archivo: str,
    usuario: UsuarioActual = Depends(require_roles(Rol.MAESTRO)),
):
    validar_organizacion(usuario, id_organizacion)
    try:
        manager = DocumentManager()
        resultado = manager.eliminar_documento(id_organizacion, nombre_archivo)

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
    usuario: UsuarioActual = Depends(require_roles(Rol.MAESTRO)),
):
    validar_organizacion(usuario, id_organizacion)

    try:
        manager = DocumentManager()
        stats = manager.obtener_estadisticas(id_organizacion)
        return {"status": "success", **stats}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/formatos-soportados")
async def obtener_formatos_soportados(
    usuario: UsuarioActual = Depends(get_current_user),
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
