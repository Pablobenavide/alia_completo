import logging
from dataclasses import dataclass, field
from typing import Optional, List, Dict, Any

from app.modules.knowledge.regulatory.smart_retriever import SmartRetriever
from app.modules.knowledge.regulatory.vector_store import CollectionManager
from app.modules.business_context.service import ContextoEmpresarialService

logger = logging.getLogger(__name__)

# Configuración de top-k por defecto
DEFAULT_TOP_K_NORMATIVO = 3   # Chunks del marco normativo legal
DEFAULT_TOP_K_INTERNO = 3     # Chunks de la base de conocimiento interna
UMBRAL_RELEVANCIA = 0.3       # Score mínimo para considerar un chunk relevante

@dataclass
class FragmentoContexto:
    """Un fragmento individual recuperado de ChromaDB."""
    texto: str
    fuente: str
    score: float
    metadata: dict = field(default_factory=dict)

@dataclass
class ContextoNormativo:
    fragmentos_normativos: List[FragmentoContexto] = field(default_factory=list)
    fragmentos_internos: List[FragmentoContexto] = field(default_factory=list)
    fragmentos_empresariales: List[FragmentoContexto] = field(default_factory=list)
    hay_contexto: bool = False
    mensaje_sin_contexto: str = ""
    stats: dict = field(default_factory=dict)

    @property
    def total_fragmentos(self) -> int:
        return (
            len(self.fragmentos_normativos)
            + len(self.fragmentos_internos)
            + len(self.fragmentos_empresariales)
        )

    @property
    def texto_contexto_combinado(self) -> str:
        if not self.hay_contexto:
            return self.mensaje_sin_contexto

        partes = []

        if self.fragmentos_normativos:
            partes.append("=== NORMATIVA LEGAL APLICABLE ===")
            for frag in self.fragmentos_normativos:
                fuente = frag.metadata.get("document_source", "Marco Normativo")
                partes.append(f"[Fuente: {fuente}] (Relevancia: {frag.score:.2f})\n{frag.texto}\n")

        if self.fragmentos_internos:
            partes.append("=== DOCUMENTACIÓN INTERNA DE LA ORGANIZACIÓN ===")
            for frag in self.fragmentos_internos:
                fuente = frag.metadata.get("document_source", frag.metadata.get("nombre_archivo", "Base de Conocimiento"))
                partes.append(f"[Fuente: {fuente}] (Relevancia: {frag.score:.2f})\n{frag.texto}\n")

        if self.fragmentos_empresariales:
            partes.append("=== DATOS OPERATIVOS DEL SISTEMA EMPRESARIAL ===")
            for frag in self.fragmentos_empresariales:
                partes.append(f"[Fuente: {frag.fuente}]\n{frag.texto}\n")

        return "\n".join(partes)

class RAGContextRetriever:

    def __init__(self, smart_retriever: Optional[SmartRetriever] = None):
        self.retriever = smart_retriever or SmartRetriever()
        logger.info("RAGContextRetriever inicializado correctamente.")

    def buscar_contexto(
        self,
        query: str,
        id_organizacion: str,
        id_marco_normativo: Optional[str] = None,
        area: Optional[str] = None,
        tipo_solicitud: Optional[str] = None,
        tracking_number: Optional[str] = None,
        external_reference: Optional[str] = None,
    ) -> ContextoNormativo:

        if not id_organizacion or not id_organizacion.strip():
            logger.error("Intento de búsqueda sin id_organizacion.")
            raise ValueError(
                "El parámetro 'id_organizacion' es obligatorio para garantizar "
                "el aislamiento de datos entre organizaciones."
            )

        logger.info(
            f"Búsqueda RAG → org={id_organizacion}, "
            f"marco={id_marco_normativo}, área={area}, tipo={tipo_solicitud}"
        )

        resultados_brutos = self.retriever.retrieve_combined(
            query_text=query,
            id_organizacion=id_organizacion,
            id_marco_normativo=id_marco_normativo or "sic-marco-normativo-colombia-v1",
            department_code=area,
            ticket_type=tipo_solicitud,
        )

        fragmentos_normativos_globales = self._mapear_a_fragmentos(
            resultados_brutos.get("marco_normativo", []), "marco_normativo"
        )
        fragmentos_org = self._mapear_a_fragmentos(
            resultados_brutos.get("base_conocimiento", []), "base_conocimiento"
        )

        # HU-17: Separar fragmentos de la organización entre normativa legal externa e interna
        fragmentos_legales_org = [
            f for f in fragmentos_org
            if f.metadata.get("tipo_documento") == "NORMATIVA_LEGAL_EXTERNA"
        ]
        fragmentos_internos = [
            f for f in fragmentos_org
            if f.metadata.get("tipo_documento") != "NORMATIVA_LEGAL_EXTERNA"
        ]
        fragmentos_normativos = fragmentos_legales_org + fragmentos_normativos_globales

        registros_empresariales = ContextoEmpresarialService.buscar_contexto(
            id_organizacion=id_organizacion,
            tracking_number=tracking_number or "",
            external_reference=external_reference,
        )
        fragmentos_empresariales = [
            FragmentoContexto(
                texto=record["text"],
                fuente=record["source"],
                score=1.0,
                metadata={"document_source": record["source"]},
            )
            for record in registros_empresariales
        ]

        fragmentos_normativos = self._filtrar_por_relevancia(fragmentos_normativos, UMBRAL_RELEVANCIA)
        fragmentos_internos = self._filtrar_por_relevancia(fragmentos_internos, UMBRAL_RELEVANCIA)
        stats = dict(resultados_brutos.get("stats", {}))
        chars_empresariales = sum(
            len(fragmento.texto) for fragmento in fragmentos_empresariales
        )
        stats["chunks_empresariales"] = len(fragmentos_empresariales)
        stats["total_chunks"] = stats.get("total_chunks", 0) + len(
            fragmentos_empresariales
        )
        stats["total_chars"] = stats.get("total_chars", 0) + chars_empresariales
        stats["estimated_context_tokens"] = (
            stats.get("estimated_context_tokens", 0) + chars_empresariales // 4
        )

        if not fragmentos_normativos and not fragmentos_internos and not fragmentos_empresariales:
            logger.warning(f"No se encontró contexto relevante para la query en org {id_organizacion}.")
            return self._construir_respuesta_sin_contexto(id_organizacion, area, tipo_solicitud)

        logger.info(
            "Recuperados %s normativos, %s internos y %s registros empresariales.",
            len(fragmentos_normativos),
            len(fragmentos_internos),
            len(fragmentos_empresariales),
        )

        return ContextoNormativo(
            fragmentos_normativos=fragmentos_normativos,
            fragmentos_internos=fragmentos_internos,
            fragmentos_empresariales=fragmentos_empresariales,
            hay_contexto=True,
            stats=stats,
        )

    def _mapear_a_fragmentos(self, resultados: List[Dict], tipo_fuente: str) -> List[FragmentoContexto]:
        fragmentos = []
        for res in resultados:
            texto = res.get("text", "")
            score = res.get("score", 0.0)
            metadata = res.get("metadata", {})

            # HU-17: Documentos desactivados no deben recuperarse en RAG
            if metadata.get("activo") in (False, "N", "false", "FALSE", 0):
                continue

            if texto:
                fragmentos.append(
                    FragmentoContexto(
                        texto=texto,
                        fuente=tipo_fuente,
                        score=score,
                        metadata=metadata,
                    )
                )
        return fragmentos

    def _filtrar_por_relevancia(self, fragmentos: List[FragmentoContexto], umbral: float) -> List[FragmentoContexto]:
        return [f for f in fragmentos if f.score >= umbral]

    def _construir_respuesta_sin_contexto(
        self, id_organizacion: str, area: Optional[str], tipo_solicitud: Optional[str]
    ) -> ContextoNormativo:
        mensaje = (
            f"No se encontró información relevante en la base de conocimiento para "
            f"la organización '{id_organizacion}'"
        )
        if area:
            mensaje += f", área '{area}'"
        if tipo_solicitud:
            mensaje += f", tipo de solicitud '{tipo_solicitud}'"

        return ContextoNormativo(
            hay_contexto=False,
            mensaje_sin_contexto=mensaje,
            stats={},
        )
