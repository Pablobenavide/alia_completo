import logging
from typing import Optional
from dataclasses import dataclass, field

from llama_index.core.llms import ChatMessage, MessageRole

from app.modules.rag.retriever import RAGContextRetriever, ContextoNormativo
from app.modules.rag.prompt_builder import PromptBuilder
from app.modules.rag.llm_client import obtener_llm

logger = logging.getLogger(__name__)

DEFAULT_MARCO_NORMATIVO = "sic-marco-normativo-colombia-v1"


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
    ) -> ResultadoBorradorPQR:
        import json
        import re

        advertencias: list[str] = []

        contexto = self.buscar_contexto_para_pqr(
            texto_pqr=texto_pqr,
            id_organizacion=id_organizacion,
            area=area,
            tipo_solicitud=tipo_solicitud,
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

        tokens_entrada = self._estimar_tokens(prompt_sistema, prompt_usuario)

        mensajes = [
            ChatMessage(role=MessageRole.SYSTEM, content=prompt_sistema),
            ChatMessage(role=MessageRole.USER, content=prompt_usuario),
        ]

        logger.info(f"Generando PQR org={id_organizacion}, tokens_in={tokens_entrada}")

        try:
            respuesta_llm = await self.llm.achat(mensajes)
            respuesta_cruda = respuesta_llm.message.content or ""
        except Exception as e:
            logger.error(f"Error LLM: {e}")
            raise

        tokens_salida = self._estimar_tokens(respuesta_cruda)

        borrador = respuesta_cruda
        
        llm_data = {}
        decision = "procedente" # Fallback por defecto
        match = re.search(r'\{.*\}', respuesta_cruda, re.DOTALL)
        if match:
            try:
                llm_data = json.loads(match.group(0))
                decision_raw = llm_data.get("decision", "procedente").lower()
                if "no" in decision_raw:
                    decision = "no_procedente"
                elif "parcial" in decision_raw:
                    decision = "parcial"
                else:
                    decision = "procedente"
            except json.JSONDecodeError:
                advertencias.append("El LLM no retornó un JSON válido.")
        else:
            advertencias.append("No se detectó un JSON en la respuesta del modelo.")

        plantilla_texto = None
        try:
            from app.db.postgres import get_db
            from app.models.plantilla_respuesta import PlantillaRespuesta
            with get_db() as db:
                plantilla = db.query(PlantillaRespuesta).filter(
                    PlantillaRespuesta.id_organizacion == id_organizacion,
                    PlantillaRespuesta.tipo_resolucion == decision,
                    PlantillaRespuesta.activa == True
                ).first()
                
                if plantilla:
                    plantilla_texto = plantilla.contenido
                else:
                    advertencias.append(f"No hay plantilla activa para la decisión: {decision}.")
        except Exception as e:
            logger.error(f"Error al buscar plantilla para {decision}: {e}")
            advertencias.append("No se pudo cargar la plantilla desde la base de datos.")

        if plantilla_texto:
            borrador = plantilla_texto
            
            for key, valor in llm_data.items():
                if key != "decision":
                    # Busca [[resumen_reclamacion]], [[respuesta_formal]], etc.
                    borrador = borrador.replace(f"[[{key}]]", str(valor))
            
            # Limpiar etiquetas del LLM que hayan quedado vacías en la plantilla
            borrador = re.sub(r'\[\[(.*?)\]\]', "", borrador)

            # Inyectar variables administrativas PII 
            if variables_sistema:
                for k, v in variables_sistema.items():
                    borrador = borrador.replace(f"{{{{{k}}}}}", str(v))
                    borrador = borrador.replace(k, str(v))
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
    ) -> ContextoNormativo:
        
        logger.info(
            f"Buscando contexto para PQR → org={id_organizacion}, área={area}"
        )
        return self.retriever.buscar_contexto(
            query=texto_pqr,
            id_organizacion=id_organizacion,
            id_marco_normativo=self.id_marco_normativo,
            area=area,
            tipo_solicitud=tipo_solicitud,
        )

    def _estimar_tokens(self, *textos: str) -> int:

        total_chars = sum(len(t) for t in textos if t)
        return max(1, total_chars // 4)
