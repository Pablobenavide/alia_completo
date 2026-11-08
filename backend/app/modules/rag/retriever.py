import logging
from dataclasses import dataclass, field
from typing import Optional, List, Dict, Any

from app.modules.knowledge.regulatory.smart_retriever import SmartRetriever
from app.modules.knowledge.regulatory.vector_store import CollectionManager
from app.modules.business_context.service import ContextoEmpresarialService

logger = logging.getLogger(__name__)

# Configuración de chunks: 2 de reglamento nacional, 2 o 1 de reglamento interno
DEFAULT_TOP_K_NORMATIVO = 2   # Máximo 2 chunks del marco normativo nacional
DEFAULT_TOP_K_INTERNO = 2     # Máximo 2 chunks de reglamentación interna (o 1 si no hay más relevante)
UMBRAL_RELEVANCIA = 0.20      # Score mínimo para considerar un chunk relevante
UMBRAL_RELEVANCIA_MODERADO = 0.15  # Umbral para rescate de chunks cuando no hay más información relevante

@dataclass
class FragmentoContexto:
    """Un fragmento individual recuperado de ChromaDB o base de datos."""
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
                fuente = frag.metadata.get("document_source", "Marco Normativo Nacional")
                partes.append(f"[Fuente: {fuente}] (Relevancia: {frag.score:.2f})\n{frag.texto}\n")

        if self.fragmentos_internos:
            partes.append("=== DOCUMENTACIÓN INTERNA DE LA ORGANIZACIÓN ===")
            for frag in self.fragmentos_internos:
                fuente = frag.metadata.get("document_source", frag.metadata.get("nombre_archivo", "Reglamento Interno"))
                partes.append(f"[Fuente: {fuente}] (Relevancia: {frag.score:.2f})\n{frag.texto}\n")

        if self.fragmentos_empresariales:
            partes.append("=== DATOS OPERATIVOS DEL SISTEMA EMPRESARIAL ===")
            for frag in self.fragmentos_empresariales:
                partes.append(f"[Fuente: {frag.fuente}]\n{frag.texto}\n")

        return "\n".join(partes)

def serializar_fuentes_rag(contexto: Optional[ContextoNormativo]) -> List[Dict[str, Any]]:
    """Convierte el ContextoNormativo en un listado unificado y estructurado de fuentes para el analista.
    
    Cubre explícitamente:
    1. Norma Nacional (fragmentos_normativos)
    2. Norma Interna (fragmentos_internos)
    3. Información de la base relacional con datos de cuenta y transacciones (fragmentos_empresariales)
    """
    if not contexto:
        return []

    fuentes: List[Dict[str, Any]] = []

    # 1. Norma Nacional (Marco Legal Nacional)
    for idx, f in enumerate(contexto.fragmentos_normativos or [], 1):
        metadata = getattr(f, "metadata", {}) or {}
        doc_src = metadata.get("document_source") or metadata.get("nombre_archivo") or "Marco Normativo Nacional"
        score = getattr(f, "score", None)
        pct = f"{round(score * 100)}%" if isinstance(score, (int, float)) else "Relevante"
        fuentes.append({
            "id": f"norma-nac-{idx}",
            "tipo": "norma_nacional",
            "categoria": "Norma Nacional",
            "titulo": doc_src,
            "origen": "Marco Normativo Nacional (Leyes y Decretos SIC)",
            "cita": f.texto,
            "texto": f.texto,
            "relevancia": f"{pct} Relevancia Legal",
            "relevanciaClass": "bg-blue-100 text-blue-700 dark:bg-blue-900/40 dark:text-blue-300",
            "iconColor": "text-blue-600",
            "borde": "border-blue-400",
            "metadata": metadata,
        })

    # 2. Norma Interna (Reglamentos y Políticas de la Organización)
    for idx, f in enumerate(contexto.fragmentos_internos or [], 1):
        metadata = getattr(f, "metadata", {}) or {}
        doc_src = metadata.get("document_source") or metadata.get("nombre_archivo") or "Reglamento Interno"
        score = getattr(f, "score", None)
        pct = f"{round(score * 100)}%" if isinstance(score, (int, float)) else "Relevante"
        nombre_arch = metadata.get("nombre_archivo")
        origen_desc = f"Reglamento y Política Interna: {nombre_arch}" if nombre_arch else "Documentación y Política Interna"
        fuentes.append({
            "id": f"norma-int-{idx}",
            "tipo": "norma_interna",
            "categoria": "Norma Interna",
            "titulo": doc_src,
            "origen": origen_desc,
            "cita": f.texto,
            "texto": f.texto,
            "relevancia": f"{pct} Relevancia Interna",
            "relevanciaClass": "bg-purple-100 text-purple-700 dark:bg-purple-900/40 dark:text-purple-300",
            "iconColor": "text-purple-600",
            "borde": "border-purple-400",
            "metadata": metadata,
        })

    # 3. Base Relacional (Cuentas, Compras, Facturas, Casos Operativos)
    for idx, f in enumerate(contexto.fragmentos_empresariales or [], 1):
        fuente_tipo = getattr(f, "fuente", "Sistema Empresarial")
        if "Cuenta" in fuente_tipo:
            titulo = "Datos de Cuenta y Productos Financieros"
            tabla_origen = "external_system.account"
        elif "Compra" in fuente_tipo:
            titulo = "Registro de Compra y Factura"
            tabla_origen = "external_system.purchase"
        elif "Cliente" in fuente_tipo:
            titulo = "Perfil y Datos del Cliente"
            tabla_origen = "external_system.customer_profile"
        else:
            titulo = f"Caso Operativo y Servicio ({fuente_tipo})"
            tabla_origen = "external_system.service_case"

        fuentes.append({
            "id": f"base-rel-{idx}",
            "tipo": "base_relacional",
            "categoria": "Base Relacional (Datos de Cuenta)",
            "titulo": f"{titulo} ({fuente_tipo})",
            "origen": f"Base de Datos Relacional: {tabla_origen}",
            "cita": f.texto,
            "texto": f.texto,
            "relevancia": "Dato Relacional Validado",
            "relevanciaClass": "bg-emerald-100 text-emerald-700 dark:bg-emerald-900/40 dark:text-emerald-300",
            "iconColor": "text-emerald-600",
            "borde": "border-emerald-400",
            "metadata": getattr(f, "metadata", {}) or {},
        })

    return fuentes

class RAGContextRetriever:

    def __init__(self, smart_retriever: Optional[SmartRetriever] = None):
        self.retriever = smart_retriever or SmartRetriever(
            top_k_marco=DEFAULT_TOP_K_NORMATIVO,
            top_k_interno=DEFAULT_TOP_K_INTERNO,
        )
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
        cedula: Optional[str] = None,
        email: Optional[str] = None,
        texto_pqr: Optional[str] = None,
    ) -> ContextoNormativo:

        if not id_organizacion or not id_organizacion.strip():
            logger.error("Intento de búsqueda sin id_organizacion.")
            raise ValueError(
                "El parámetro 'id_organizacion' es obligatorio para garantizar "
                "el aislamiento de datos entre organizaciones."
            )

        logger.info(
            f"Búsqueda RAG → org={id_organizacion}, "
            f"marco={id_marco_normativo}, área={area}, tipo={tipo_solicitud}, cedula={cedula}, email={email}"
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
        fragmentos_internos_raw = [
            f for f in fragmentos_org
            if f.metadata.get("tipo_documento") != "NORMATIVA_LEGAL_EXTERNA"
        ]
        fragmentos_normativos_raw = fragmentos_legales_org + fragmentos_normativos_globales

        # 1. Dos chunks de reglamento nacional (filtrados por relevancia y ordenados desc con rescate moderado)
        normativos_ordenados = sorted(fragmentos_normativos_raw, key=lambda f: f.score, reverse=True)
        normativos_relevantes = [f for f in normativos_ordenados if f.score >= UMBRAL_RELEVANCIA]
        if len(normativos_relevantes) >= DEFAULT_TOP_K_NORMATIVO:
            fragmentos_normativos = normativos_relevantes[:DEFAULT_TOP_K_NORMATIVO]
        elif normativos_relevantes:
            fragmentos_normativos = normativos_relevantes[:1]
        else:
            # Rescate de chunks legales con relevancia moderada para garantizar sustento normativo
            moderados_norm = [f for f in normativos_ordenados if f.score >= UMBRAL_RELEVANCIA_MODERADO]
            fragmentos_normativos = moderados_norm[:DEFAULT_TOP_K_NORMATIVO] if moderados_norm else []

        # 2. Dos chunks de reglamento interno, o uno si no existe más información relevante
        internos_ordenados = sorted(fragmentos_internos_raw, key=lambda f: f.score, reverse=True)
        internos_relevantes = [f for f in internos_ordenados if f.score >= UMBRAL_RELEVANCIA]
        if len(internos_relevantes) >= 2:
            fragmentos_internos = internos_relevantes[:2]
        elif len(internos_relevantes) == 1:
            fragmentos_internos = internos_relevantes[:1]
        else:
            # Rescate de 1 chunk si existe al menos uno con relevancia moderada
            moderados = [f for f in internos_ordenados if f.score >= UMBRAL_RELEVANCIA_MODERADO]
            fragmentos_internos = moderados[:1] if moderados else []

        # 3. Datos del sistema empresarial (ERP, CRM, Facturación):
        # Relaciona por cédula primero y si no por correo electrónico, optimizado según reclamo
        call_kwargs = {
            "id_organizacion": id_organizacion,
            "tracking_number": tracking_number or "",
            "external_reference": external_reference,
        }
        if cedula is not None:
            call_kwargs["cedula"] = cedula
        if email is not None:
            call_kwargs["email"] = email
        if texto_pqr is not None:
            call_kwargs["texto_pqr"] = texto_pqr
        elif cedula is not None or email is not None:
            call_kwargs["texto_pqr"] = query

        registros_empresariales = ContextoEmpresarialService.buscar_contexto(**call_kwargs)
        fragmentos_empresariales = [
            FragmentoContexto(
                texto=record["text"],
                fuente=record["source"],
                score=1.0,
                metadata={"document_source": record["source"]},
            )
            for record in registros_empresariales
        ]

        stats = dict(resultados_brutos.get("stats", {}))
        chars_empresariales = sum(
            len(fragmento.texto) for fragmento in fragmentos_empresariales
        )
        stats["chunks_marco"] = len(fragmentos_normativos)
        stats["chunks_internos"] = len(fragmentos_internos)
        stats["chunks_empresariales"] = len(fragmentos_empresariales)
        stats["total_chunks"] = len(fragmentos_normativos) + len(fragmentos_internos) + len(fragmentos_empresariales)
        stats["total_chars"] = (
            sum(len(f.texto) for f in fragmentos_normativos)
            + sum(len(f.texto) for f in fragmentos_internos)
            + chars_empresariales
        )
        stats["estimated_context_tokens"] = stats["total_chars"] // 4

        if not fragmentos_normativos and not fragmentos_internos and not fragmentos_empresariales:
            logger.warning(f"No se encontró contexto relevante para la query en org {id_organizacion}.")
            return self._construir_respuesta_sin_contexto(id_organizacion, area, tipo_solicitud)

        logger.info(
            "Recuperados %s normativos (nacional), %s internos y %s registros empresariales.",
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
