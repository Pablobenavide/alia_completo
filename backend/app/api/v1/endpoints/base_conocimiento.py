from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from typing import Optional

from app.modules.seguridad.dependencies import (
    exigir_misma_organizacion,
    obtener_usuario_actual,
)
from app.modules.rag.service import RAGOrchestrationService
from app.modules.rag.retriever import RAGContextRetriever
from app.api.v1.endpoints.auth import (
    UsuarioActual,
    require_permission,
    validar_organizacion,
)

router = APIRouter(prefix="/base-conocimiento", tags=["RAG / Base de Conocimiento"])


class BusquedaContextoRequest(BaseModel):
    texto_consulta: str = Field(
        ...,
        description="Texto de la PQR o consulta para buscar contexto relevante",
        min_length=10,
    )
    id_organizacion: str = Field(
        ...,
        description="ID de la organización (filtro obligatorio de aislamiento)",
    )
    area: Optional[str] = Field(
        None,
        description="Código del área/departamento (ej: SIC-PC, SIC-PDP)",
    )
    tipo_solicitud: Optional[str] = Field(
        None,
        description="Tipo de PQR: peticion, queja, reclamo, denuncia, sugerencia",
    )


class GenerarBorradorRequest(BaseModel):
    texto_pqr: str = Field(
        ...,
        description="Texto completo de la PQR del ciudadano",
        min_length=10,
    )
    id_organizacion: str = Field(
        ...,
        description="ID de la organización (filtro obligatorio de aislamiento)",
    )
    area: Optional[str] = Field(
        None,
        description="Código del área/departamento",
    )
    tipo_solicitud: Optional[str] = Field(
        None,
        description="Tipo de PQR",
    )
    variables_sistema: Optional[dict] = Field(
        default_factory=dict,
        description="Variables administrativas (ej. numero_ticket, nombre_solicitante) para la plantilla",
    )


@router.post("/buscar-contexto")
async def buscar_contexto_normativo(
    request: BusquedaContextoRequest,
    usuario: dict = Depends(obtener_usuario_actual),
):
    exigir_misma_organizacion(request.id_organizacion, usuario)
    try:
        service = RAGOrchestrationService()
        contexto = service.buscar_contexto_para_pqr(
            texto_pqr=request.texto_consulta,
            id_organizacion=str(usuario["id_organizacion"]),
            area=request.area,
            tipo_solicitud=request.tipo_solicitud,
        )

        return {
            "status": "success",
            "hay_contexto": contexto.hay_contexto,
            "total_fragmentos": contexto.total_fragmentos,
            "fragmentos_normativos": [
                {
                    "texto": f.texto,
                    "fuente": f.fuente,
                    "score": f.score,
                    "metadata": f.metadata,
                }
                for f in contexto.fragmentos_normativos
            ],
            "fragmentos_internos": [
                {
                    "texto": f.texto,
                    "fuente": f.fuente,
                    "score": f.score,
                    "metadata": f.metadata,
                }
                for f in contexto.fragmentos_internos
            ],
            "stats": contexto.stats,
            "mensaje_sin_contexto": contexto.mensaje_sin_contexto or None,
        }

    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/generar-borrador")
async def generar_borrador_respuesta(
    request: GenerarBorradorRequest,
    usuario: dict = Depends(obtener_usuario_actual),
):
    exigir_misma_organizacion(request.id_organizacion, usuario)

    try:
        service = RAGOrchestrationService()
        resultado = await service.generar_borrador_respuesta(
            texto_pqr=request.texto_pqr,
            id_organizacion=str(usuario["id_organizacion"]),
            area=request.area,
            tipo_solicitud=request.tipo_solicitud,
            variables_sistema=request.variables_sistema,
        )

        return {
            "status": "success",
            "borrador": resultado.borrador,
            "advertencias": resultado.advertencias,
            "tokens_estimados": resultado.tokens_estimados,
            "contexto": {
                "hay_contexto": resultado.contexto_utilizado.hay_contexto,
                "total_fragmentos": resultado.contexto_utilizado.total_fragmentos,
                "stats": resultado.contexto_utilizado.stats,
            },
            "metadata_generacion": resultado.metadata_generacion,
        }

    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
