import logging
import asyncio
import json
import re
import time
from typing import Optional
from dataclasses import dataclass, field

from llama_index.core.llms import ChatMessage, MessageRole

from app.core.config import settings
from app.modules.rag.retriever import RAGContextRetriever, ContextoNormativo
from app.modules.rag.prompt_builder import PromptBuilder
from app.modules.rag.llm_client import obtener_llm

logger = logging.getLogger(__name__)

DEFAULT_MARCO_NORMATIVO = "sic-marco-normativo-colombia-v1"

def _obtener_plantilla_respuesta(id_organizacion: str, decision: str) -> Optional[str]:
    if not id_organizacion or not str(id_organizacion).strip():
        raise ValueError("El parámetro 'id_organizacion' es obligatorio para obtener la plantilla de respuesta.")
    from app.db.postgres import get_db
    from app.models.response_template import PlantillaRespuesta

    with get_db() as db:
        plantilla = db.query(PlantillaRespuesta).filter(
            PlantillaRespuesta.id_organizacion == id_organizacion,
            PlantillaRespuesta.tipo_resolucion == decision,
            PlantillaRespuesta.activa.is_(True),
        ).first()
        return plantilla.contenido if plantilla else None

def _parsear_respuesta_llm(respuesta: str) -> tuple[dict, str]:
    respuesta_json = re.sub(
        r"^\s*```(?:json)?\s*|\s*```\s*$",
        "",
        respuesta,
        flags=re.IGNORECASE,
    ).strip()
    try:
        datos = json.loads(respuesta_json)
    except json.JSONDecodeError as error:
        raise ValueError("El LLM no devolvió un objeto JSON válido.") from error

    campos_requeridos = {
        "decision",
        "resumen_reclamacion",
        "respuesta_formal",
        "accion_solucion",
        "aspectos_procedentes",
        "aspectos_improcedentes",
    }
    if not isinstance(datos, dict) or not campos_requeridos.issubset(datos):
        raise ValueError("El JSON del LLM no cumple la estructura de respuesta requerida.")
    if any(not isinstance(datos[field], str) for field in campos_requeridos):
        raise ValueError("Los campos de la respuesta JSON del LLM deben ser texto.")

    decision = datos["decision"].strip().lower()
    if decision not in {"procedente", "no_procedente", "parcial"}:
        raise ValueError(f"Decisión de LLM no válida: {decision!r}.")
    return datos, decision

@dataclass
class ResultadoBorradorPQR:
    borrador: str
    contexto_utilizado: ContextoNormativo
    id_organizacion: str
    advertencias: list[str] = field(default_factory=list)
    tokens_estimados: dict = field(default_factory=dict)
    metadata_generacion: dict = field(default_factory=dict)

class RAGOrchestrationService:

    def __init__(self, id_marco_normativo: str = DEFAULT_MARCO_NORMATIVO) -> None:
        self.id_marco_normativo = id_marco_normativo
        self.retriever = RAGContextRetriever()
        self.prompt_builder = PromptBuilder()
        self.llm = obtener_llm()

        logger.info(
            f"RAGOrchestrationService inicializado: "
            f"marco={id_marco_normativo}"
        )

    async def generar_borrador_respuesta(
        self,
        texto_pqr: str,
        id_organizacion: str,
        area: Optional[str] = None,
        tipo_solicitud: Optional[str] = None,
        variables_sistema: Optional[dict] = None,
        external_reference: Optional[str] = None,
        tracking_number: Optional[str] = None,
    ) -> ResultadoBorradorPQR:
        if not id_organizacion or not str(id_organizacion).strip():
            raise ValueError("El parámetro 'id_organizacion' es obligatorio para generar el borrador.")
        advertencias: list[str] = []

        contexto = await asyncio.to_thread(
            self.buscar_contexto_para_pqr,
            texto_pqr,
            id_organizacion,
            area,
            tipo_solicitud,
            external_reference,
            tracking_number,
        )

        if not contexto.hay_contexto:
            advertencias.append("No se encontró contexto específico.")
            logger.warning(f"Sin contexto para PQR org={id_organizacion}.")

        prompt_sistema = self.prompt_builder.construir_prompt_sistema()

        if contexto.hay_contexto:
            prompt_usuario = self.prompt_builder.construir_prompt_usuario(
                texto_pqr=texto_pqr,
                contexto_normativo=contexto
            )
        else:
            prompt_usuario = self.prompt_builder.construir_prompt_sin_contexto(texto_pqr)

        # HU-19 / Ley 1581: Garantizar que NINGÚN prompt contenga datos personales o sensibles
        from app.modules.compliance.pii_detector import sanitizar_prompt_para_llm
        prompt_usuario = sanitizar_prompt_para_llm(prompt_usuario)

        tokens_entrada = self._estimar_tokens(prompt_sistema, prompt_usuario)

        mensajes = [
            ChatMessage(role=MessageRole.SYSTEM, content=prompt_sistema),
            ChatMessage(role=MessageRole.USER, content=prompt_usuario),
        ]

        logger.info(f"Generando PQR org={id_organizacion}, tokens_in={tokens_entrada}")

        inicio_llm = time.perf_counter()
        respuesta_llm = await asyncio.wait_for(
            self.llm.achat(mensajes),
            timeout=settings.llm_timeout_seconds,
        )
        respuesta_cruda = respuesta_llm.message.content or ""
        latencia_llm_ms = round((time.perf_counter() - inicio_llm) * 1000)

        tokens_salida = self._estimar_tokens(respuesta_cruda)

        llm_data, decision = _parsear_respuesta_llm(respuesta_cruda)
        borrador = ""

        plantilla_texto = await asyncio.to_thread(
            _obtener_plantilla_respuesta,
            id_organizacion,
            decision,
        )
        if not plantilla_texto:
            advertencias.append(f"No hay plantilla activa para la decisión: {decision}.")

        if plantilla_texto:
            borrador = plantilla_texto
            
            # Recopilar todos los valores de reemplazo (LLM + variables del sistema / usuario / ticket)
            valores_reemplazo = dict(llm_data)
            if "decision" in valores_reemplazo:
                valores_reemplazo["decision_formateada"] = decision.replace("_", " ").capitalize()
            
            if variables_sistema:
                valores_reemplazo.update(variables_sistema)
                # Aliases comunes para facilitar la redacción de plantillas
                if "numero_ticket" in variables_sistema:
                    valores_reemplazo["ticket"] = variables_sistema["numero_ticket"]
                    valores_reemplazo["radicado"] = variables_sistema["numero_ticket"]
                if "nombre_solicitante" in variables_sistema:
                    valores_reemplazo["nombre_usuario"] = variables_sistema["nombre_solicitante"]
                    valores_reemplazo["cliente"] = variables_sistema["nombre_solicitante"]
                    valores_reemplazo["usuario"] = variables_sistema["nombre_solicitante"]
                if "correo_solicitante" in variables_sistema:
                    valores_reemplazo["correo"] = variables_sistema["correo_solicitante"]
                    valores_reemplazo["email"] = variables_sistema["correo_solicitante"]

            # Garantizar que siempre exista fecha_respuesta formateada formalmente en español
            from datetime import datetime as dt
            ahora = dt.now()
            meses_es = [
                "enero", "febrero", "marzo", "abril", "mayo", "junio",
                "julio", "agosto", "septiembre", "octubre", "noviembre", "diciembre"
            ]
            fecha_actual_formal = f"{ahora.day} de {meses_es[ahora.month - 1]} de {ahora.year}"
            fecha_actual_corta = ahora.strftime("%d/%m/%Y")

            valores_reemplazo.setdefault("fecha_respuesta", fecha_actual_formal)
            valores_reemplazo.setdefault("fecha_de_respuesta", fecha_actual_formal)
            valores_reemplazo.setdefault("fecha_emision", fecha_actual_formal)
            valores_reemplazo.setdefault("fecha", fecha_actual_formal)
            valores_reemplazo.setdefault("fecha_radicacion", fecha_actual_formal)
            valores_reemplazo.setdefault("fecha_respuesta_corta", fecha_actual_corta)

            for k, val in valores_reemplazo.items():
                if val is not None:
                    str_val = str(val)
                    # Reemplazar marcadores entre paréntesis: (campo), corchetes: [[campo]] o llaves: {{campo}}
                    patron = re.compile(
                        rf"(\({re.escape(k)}\)|\[\[{re.escape(k)}\]\]|\{{{{{re.escape(k)}\}}}})",
                        re.IGNORECASE,
                    )
                    borrador = patron.sub(lambda _: str_val, borrador)

            # Limpiar etiquetas que hayan quedado vacías en la plantilla
            borrador = re.sub(r'\[\[(.*?)\]\]', "", borrador)
            borrador = re.sub(r'\{\{(.*?)\}\}', "", borrador)
        else:
            borrador = f"Decisión sugerida: {decision.upper()}\n\n"
            for k, v in llm_data.items():
                if k != "decision" and v:
                    borrador += f"--- {k.replace('_', ' ').upper()} ---\n{v}\n\n"

        tokens_estimados = {
            "entrada": tokens_entrada,
            "salida": tokens_salida,
            "total": tokens_entrada + tokens_salida,
            "contexto_chunks": contexto.total_fragmentos,
        }

        logger.info(
            f"Borrador generado → "
            f"tokens_total≈{tokens_estimados['total']}, "
            f"chunks_contexto={contexto.total_fragmentos}"
        )

        modelo_usado = "desconocido"
        if hasattr(self.llm, "metadata") and hasattr(self.llm.metadata, "model_name"):
            modelo_usado = self.llm.metadata.model_name
        elif hasattr(self.llm, "model"):
            modelo_usado = self.llm.model

        return ResultadoBorradorPQR(
            borrador=borrador,
            contexto_utilizado=contexto,
            id_organizacion=id_organizacion,
            advertencias=advertencias,
            tokens_estimados=tokens_estimados,
            metadata_generacion={
                "decision": decision,
                "latencia_ms": latencia_llm_ms,
                "modelo": modelo_usado,
                "modelo_usado": modelo_usado,
                "marco_normativo": self.id_marco_normativo,
                "area_filtro": area,
                "tipo_solicitud_filtro": tipo_solicitud,
            },
        )

    def buscar_contexto_para_pqr(
        self,
        texto_pqr: str,
        id_organizacion: str,
        area: Optional[str] = None,
        tipo_solicitud: Optional[str] = None,
        external_reference: Optional[str] = None,
        tracking_number: Optional[str] = None,
    ) -> ContextoNormativo:
        if not id_organizacion or not str(id_organizacion).strip():
            raise ValueError("El parámetro 'id_organizacion' es obligatorio para buscar contexto.")
        
        logger.info(
            f"Buscando contexto para PQR → org={id_organizacion}, área={area}"
        )
        return self.retriever.buscar_contexto(
            query=texto_pqr,
            id_organizacion=id_organizacion,
            id_marco_normativo=self.id_marco_normativo,
            area=area,
            tipo_solicitud=tipo_solicitud,
            external_reference=external_reference,
            tracking_number=tracking_number,
        )

    def _estimar_tokens(self, *textos: str) -> int:

        total_chars = sum(len(t) for t in textos if t)
        return max(1, total_chars // 4)
