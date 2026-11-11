import logging
import asyncio
import json
import re
import time
from typing import Optional, Any
from dataclasses import dataclass, field

from llama_index.core.llms import ChatMessage, MessageRole

from app.core.config import settings
from app.modules.rag.retriever import RAGContextRetriever, ContextoNormativo
from app.modules.rag.prompt_builder import PromptBuilder
from app.modules.rag.llm_client import obtener_llm, LLMClient, LLMResponse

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

def _extraer_json_de_texto(respuesta: str) -> dict:
    """Extrae el objeto JSON desde una respuesta del LLM, soportando bloques de código o texto libre."""
    texto = (respuesta or "").strip()
    # 1. Intentar buscar bloque markdown ```json ... ```
    match_bloque = re.search(r"```(?:json)?\s*(\{[\s\S]*?\})\s*```", texto, re.IGNORECASE)
    if match_bloque:
        try:
            return json.loads(match_bloque.group(1).strip())
        except json.JSONDecodeError:
            pass

    # 2. Intentar buscar el primer '{' y último '}'
    inicio = texto.find("{")
    fin = texto.rfind("}")
    if inicio != -1 and fin != -1 and fin > inicio:
        candidato = texto[inicio : fin + 1].strip()
        try:
            return json.loads(candidato)
        except json.JSONDecodeError:
            pass

    # 3. Limpiar backticks y probar directo
    candidato = re.sub(
        r"^\s*```(?:json)?\s*|\s*```\s*$",
        "",
        texto,
        flags=re.IGNORECASE,
    ).strip()
    return json.loads(candidato)


def _normalizar_decision(decision_raw: str) -> str:
    """Normaliza la decisión devuelta por el LLM a los valores canónicos: procedente, no_procedente, parcial."""
    dec = str(decision_raw or "").strip().lower()
    dec_limpia = re.sub(r"[^\w\s_-]", "", dec).strip()
    dec_norm = dec_limpia.replace("-", "_").replace(" ", "_")

    if dec_norm in {
        "no_procedente", "noprocedente", "improcedente", "desfavorable",
        "rechazada", "rechazado", "negada", "negado", "no_ha_lugar", "nohalugar"
    }:
        return "no_procedente"
    if dec_norm in {
        "procedente", "favorable", "aprobada", "aprobado", "aceptada", "aceptado"
    }:
        return "procedente"
    if dec_norm in {
        "parcial", "parcialmente_procedente", "parcialmente", "parcial_procedente"
    }:
        return "parcial"
    raise ValueError(f"Decisión de LLM no válida: {decision_raw!r}.")


def _aspecto_improcedente_es_vacio(texto: str) -> bool:
    """Detecta si no se especificaron aspectos improcedentes (rechazos)."""
    if not texto or not isinstance(texto, str):
        return True
    t = texto.strip().lower()
    if t in {"", "-", "n/a", "na", "none", "null", "[]", "{}"}:
        return True
    frases_sin_improcedentes = [
        "ninguno",
        "ninguna",
        "no aplica",
        "no hay",
        "sin aspectos improcedentes",
        "ningún aspecto",
        "ningun aspecto",
        "0",
        "nada",
    ]
    for frase in frases_sin_improcedentes:
        if t == frase or t.startswith(frase + " ") or t.startswith(frase + ".") or t.startswith(frase + ","):
            return True
    return False


def _aspecto_procedente_es_invalido_o_vacio(texto: str) -> bool:
    """
    Detecta si aspectos_procedentes no contiene ninguna pretensión real concedida o denota rechazo/vacío.
    Evita que el LLM califique como 'parcial' cuando no se concedió nada o solo hubo explicaciones o cortesía.
    """
    if not texto or not isinstance(texto, str):
        return True
    t = texto.strip().lower()
    if t in {"", "-", "n/a", "na", "none", "null", "[]", "{}"}:
        return True

    frases_vacias = [
        "ninguno",
        "ninguna",
        "no aplica",
        "no procede",
        "no hay",
        "ningún aspecto",
        "ningun aspecto",
        "no se acepta",
        "no se acoge",
        "no se accede",
        "no tiene razon",
        "no tiene la razon",
        "no tiene la razón",
        "sin aspectos",
        "no procede ningún",
        "no procede ningun",
        "no procede ninguna",
        "ninguna pretension",
        "ninguna pretensión",
        "0",
        "nada",
    ]
    for frase in frases_vacias:
        if t == frase or t.startswith(frase + " ") or t.startswith(frase + ".") or t.startswith(frase + ","):
            return True

    # Trámites meramente informativos o de cortesía que no son pretensiones concedidas
    frases_tramite = [
        "se informa",
        "se explica",
        "se da respuesta",
        "se brinda respuesta",
        "se atiende la pqr",
        "se atiende la solicitud",
        "se atiende",
        "se aclara",
        "se valida en sistema",
        "se valido en sistema",
        "se validó en sistema",
        "se valida",
        "validacion en sistema",
        "validación en sistema",
        "validacion",
        "validación",
        "se ofrecen disculpas",
        "se ofrece disculpa",
        "atencion de la reclamacion",
        "atención de la reclamación",
        "atencion de la pqr",
        "atención de la pqr",
        "recepcion de la solicitud",
        "recepción de la solicitud",
        "revision del caso",
        "revisión del caso",
        "notificacion al usuario",
        "notificación al usuario",
    ]
    palabras_concesion = [
        "se acepta", "se accede", "se aprueba", "se autoriza", "se reembolsa",
        "se cambia", "se indemniza", "se repone", "se compensa", "se exonera",
        "a favor del usuario", "devolucion", "devolución", "abono", "reingreso",
        "favorablemente", "se concede", "se otorga"
    ]
    es_solo_tramite = any(t.startswith(ft) for ft in frases_tramite)
    tiene_concesion = any(pc in t for pc in palabras_concesion)

    if es_solo_tramite and not tiene_concesion:
        return True

    return False


def _evaluar_y_corregir_decision(datos: dict, decision_inicial: str) -> tuple[dict, str]:
    """
    Evalúa la coherencia del análisis y corrige resoluciones 'parcial' espurias.
    Si el usuario no tiene la razón o todas sus pretensiones fueron denegadas,
    la decisión debe ser obligatoriamente 'no_procedente'.
    """
    decision = decision_inicial
    aspectos_proc = datos.get("aspectos_procedentes", "").strip()
    aspectos_improc = datos.get("aspectos_improcedentes", "").strip()
    respuesta_formal = datos.get("respuesta_formal", "").lower()
    accion_solucion = datos.get("accion_solucion", "").lower()

    indicadores_rechazo_total = [
        "el usuario no tiene la razón",
        "el usuario no tiene la razon",
        "no tiene la razón",
        "no tiene la razon",
        "no es procedente la reclamación",
        "no es procedente la solicitud",
        "no es procedente el reclamo",
        "la solicitud es improcedente",
        "el reclamo es improcedente",
        "se rechaza en su totalidad",
        "se rechazan todas las pretensiones",
        "se niega la solicitud",
        "se niega la petición",
        "se niega la peticion",
        "no ha lugar a la reclamación",
        "no ha lugar a la reclamacion",
        "sin lugar a la solicitud",
        "no se accederá a lo solicitado",
        "no se accedera a lo solicitado",
        "no se realizarán acciones",
        "no se realizaran acciones",
    ]

    es_proc_vacio = _aspecto_procedente_es_invalido_o_vacio(aspectos_proc)
    es_improc_vacio = _aspecto_improcedente_es_vacio(aspectos_improc)
    rechazo_total_declarado = any(
        ind in respuesta_formal or ind in accion_solucion or ind in aspectos_improc.lower()
        for ind in indicadores_rechazo_total
    )

    if decision == "parcial":
        # Caso A: Aspecto procedente vacío, negativo o mero trámite informativo
        if es_proc_vacio:
            logger.info(
                "[Procesamiento LLM] Decisión 'parcial' corregida a 'no_procedente': "
                "aspectos_procedentes no contiene concesiones sustantivas para el usuario."
            )
            decision = "no_procedente"
            datos["aspectos_procedentes"] = ""
            if not aspectos_improc:
                datos["aspectos_improcedentes"] = datos.get("accion_solucion") or datos.get("respuesta_formal") or ""
        # Caso B: Se declaró rechazo total en respuesta formal o solución y no hay concesión sustantiva
        elif rechazo_total_declarado and not any(
            c in aspectos_proc.lower() for c in ["se acepta", "se accede", "se aprueba", "se reembolsa", "se cambia"]
        ):
            logger.info(
                "[Procesamiento LLM] Decisión 'parcial' corregida a 'no_procedente': "
                "el análisis y validación en sistema determina rechazo total de la reclamación."
            )
            decision = "no_procedente"
            datos["aspectos_procedentes"] = ""
            if not aspectos_improc:
                datos["aspectos_improcedentes"] = datos.get("accion_solucion") or datos.get("respuesta_formal") or ""
        # Caso C: Todos los aspectos son procedentes y no hay improcedentes
        elif es_improc_vacio and not es_proc_vacio:
            logger.info(
                "[Procesamiento LLM] Decisión 'parcial' corregida a 'procedente': "
                "no existen aspectos improcedentes registrados."
            )
            decision = "procedente"
            datos["aspectos_improcedentes"] = ""

    # Saneamiento de campos según la decisión final
    if decision == "no_procedente":
        datos["aspectos_procedentes"] = ""
        if not datos.get("aspectos_improcedentes"):
            datos["aspectos_improcedentes"] = datos.get("accion_solucion") or datos.get("respuesta_formal") or ""
    elif decision == "procedente":
        datos["aspectos_improcedentes"] = ""

    datos["decision"] = decision
    return datos, decision


def _sanitizar_metacontenido_respuesta(texto: str) -> str:
    """
    Elimina cualquier frase meta residual donde el LLM exponga limitaciones,
    falta de contexto interno o justificaciones técnicas sobre por qué no puede citar leyes.
    Garantiza que la respuesta de cara al usuario nunca contenga frases de fallas del sistema.
    """
    if not texto or not isinstance(texto, str):
        return ""
    patrones_prohibidos = [
        r"(?:el\s+)?contexto\s+(?:suministrado|proporcionado|aportado)?\s*no\s+incluye[^.]*?(\.|$)",
        r"no\s+se\s+(?:encontr[oó]|cuenta\s+con|suministr[oó])\s+contexto[^.]*?(\.|$)",
        r"por\s+(?:lo\s+tanto\s+)?no\s+es\s+posible\s+citar\s+disposiciones\s+espec[ií]ficas[^.]*?(\.|$)",
        r"no\s+es\s+posible\s+citar\s+disposiciones\s+espec[ií]ficas\s+porque[^.]*?(\.|$)",
        r"por\s+falta\s+de\s+contexto[^.]*?(\.|$)",
        r"el\s+caso\s+requiere\s+revisi[oó]n\s+manual\s+por\s+falta\s+de\s+contexto[^.]*?(\.|$)",
    ]
    limpio = texto
    for pat in patrones_prohibidos:
        limpio = re.sub(pat, "", limpio, flags=re.IGNORECASE)
    limpio = re.sub(r"\s{2,}", " ", limpio)
    limpio = re.sub(r"\.\s*\.", ".", limpio)
    return limpio.strip()


def _parsear_respuesta_llm(respuesta: str) -> tuple[dict, str]:
    try:
        datos = _extraer_json_de_texto(respuesta)
    except (json.JSONDecodeError, TypeError) as error:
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

    # Sanitizar metaconversación o frases de error de cara al usuario
    for campo in ["respuesta_formal", "resumen_reclamacion", "accion_solucion", "aspectos_procedentes", "aspectos_improcedentes"]:
        if campo in datos and isinstance(datos[campo], str):
            datos[campo] = _sanitizar_metacontenido_respuesta(datos[campo])

    decision_norm = _normalizar_decision(datos["decision"])
    return _evaluar_y_corregir_decision(datos, decision_norm)

@dataclass
class ResultadoBorradorPQR:
    borrador: str
    contexto_utilizado: ContextoNormativo
    id_organizacion: str
    advertencias: list[str] = field(default_factory=list)
    tokens_estimados: dict = field(default_factory=dict)
    metadata_generacion: dict = field(default_factory=dict)

class RAGOrchestrationService:
    """
    Servicio de orquestación de RAG, ensamblaje de prompts y llamada al LLM.
    HU-21: Garantiza sanitización HU-19, aislamiento de normativa multiorganización,
    invocación resiliente con timeout/reintentos y registro de métricas de consumo.
    """

    def __init__(
        self,
        id_marco_normativo: str = DEFAULT_MARCO_NORMATIVO,
        retriever: Optional[RAGContextRetriever] = None,
        prompt_builder: Optional[PromptBuilder] = None,
        llm: Optional[Any] = None,
    ) -> None:
        self.id_marco_normativo = id_marco_normativo
        self.retriever = retriever or RAGContextRetriever()
        self.prompt_builder = prompt_builder or PromptBuilder()
        self.llm = llm or obtener_llm()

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
        cedula: Optional[str] = None,
        email: Optional[str] = None,
    ) -> ResultadoBorradorPQR:
        if not id_organizacion or not str(id_organizacion).strip():
            raise ValueError("El parámetro 'id_organizacion' es obligatorio para generar el borrador.")
        advertencias: list[str] = []

        # Extraer cédula o email si vienen en variables_sistema
        cedula_sol = cedula
        email_sol = email
        if variables_sistema:
            if not cedula_sol:
                cedula_sol = (
                    variables_sistema.get("cedula_solicitante")
                    or variables_sistema.get("cedula")
                    or variables_sistema.get("documento")
                )
            if not email_sol:
                email_sol = (
                    variables_sistema.get("correo_solicitante")
                    or variables_sistema.get("email")
                    or variables_sistema.get("correo")
                )

        # 1. Recuperar contexto normativo e interno de la organización correspondiente
        contexto = await asyncio.to_thread(
            self.buscar_contexto_para_pqr,
            texto_pqr,
            id_organizacion,
            area,
            tipo_solicitud,
            external_reference,
            tracking_number,
            cedula_sol,
            email_sol,
        )

        if not contexto.hay_contexto:
            advertencias.append("No se encontró contexto específico.")
            logger.warning(f"Sin contexto para PQR org={id_organizacion}.")

        # 2. Ensamblar prompts (Sistema y Usuario)
        prompt_sistema = self.prompt_builder.construir_prompt_sistema()

        if contexto.hay_contexto:
            # HU-21 Criterio 2: El prompt nunca combina normativa de más de una organización
            # HU-21 Criterio 1: Sanitización garantizada antes y después del ensamblaje
            prompt_usuario = self.prompt_builder.construir_prompt_usuario(
                texto_pqr=texto_pqr,
                contexto_normativo=contexto,
                id_organizacion=id_organizacion,
            )
        else:
            prompt_usuario = self.prompt_builder.construir_prompt_sin_contexto(texto_pqr)

        # HU-19 / Ley 1581: Garantizar que NINGÚN prompt contenga datos personales o sensibles
        from app.modules.compliance.pii_detector import sanitizar_prompt_para_llm
        prompt_usuario = sanitizar_prompt_para_llm(prompt_usuario)

        mensajes = [
            ChatMessage(role=MessageRole.SYSTEM, content=prompt_sistema),
            ChatMessage(role=MessageRole.USER, content=prompt_usuario),
        ]

        logger.info(f"Generando PQR org={id_organizacion}...")

        # 3. Invocar al LLM con timeout, reintentos y telemetría de consumo
        inicio_llm = time.perf_counter()
        llm_disponible = True
        llm_data = {}
        decision = "manual"
        tokens_entrada = 0
        tokens_salida = 0
        latencia_llm_ms = 0
        modelo_usado = "manual-fallback"

        try:
            if hasattr(self.llm, "generar_respuesta"):
                llm_response = await self.llm.generar_respuesta(mensajes)
                respuesta_cruda = llm_response.content
                tokens_entrada = llm_response.usage.prompt_tokens
                tokens_salida = llm_response.usage.completion_tokens
                latencia_llm_ms = llm_response.usage.latency_ms
                modelo_usado = llm_response.usage.model_name
            else:
                timeout_sec = getattr(settings, "llm_timeout_seconds", 120.0)
                respuesta_llm = await asyncio.wait_for(
                    self.llm.achat(mensajes),
                    timeout=timeout_sec,
                )
                latencia_llm_ms = round((time.perf_counter() - inicio_llm) * 1000)
                if hasattr(respuesta_llm, "message") and hasattr(respuesta_llm.message, "content"):
                    respuesta_cruda = respuesta_llm.message.content or ""
                else:
                    respuesta_cruda = str(respuesta_llm)

                tokens_entrada = self._estimar_tokens(prompt_sistema, prompt_usuario)
                tokens_salida = self._estimar_tokens(respuesta_cruda)
                modelo_usado = "desconocido"
                if hasattr(self.llm, "metadata") and hasattr(self.llm.metadata, "model_name"):
                    modelo_usado = self.llm.metadata.model_name
                elif hasattr(self.llm, "model"):
                    modelo_usado = self.llm.model

            # 4. Parsear la respuesta estructurada del LLM
            llm_data, decision = _parsear_respuesta_llm(respuesta_cruda)
        except Exception as exc:
            llm_disponible = False
            latencia_llm_ms = round((time.perf_counter() - inicio_llm) * 1000)
            logger.warning(
                f"[Motor RAG] API de LLM externo no disponible o con fallo para PQR org={id_organizacion}: "
                f"{type(exc).__name__}: {exc}. Preservando {contexto.total_fragmentos} soportes "
                f"encontrados y pasando caso al asesor analista para generación manual."
            )
            advertencias.append(
                f"API de LLM externo no disponible ({type(exc).__name__}). Soportes recuperados "
                f"({contexto.total_fragmentos} fuentes) remitidos al asesor analista para selección de plantilla y redacción manual."
            )
            return ResultadoBorradorPQR(
                borrador="",
                contexto_utilizado=contexto,
                id_organizacion=id_organizacion,
                advertencias=advertencias,
                tokens_estimados={
                    "entrada": 0,
                    "salida": 0,
                    "total": 0,
                    "contexto_chunks": contexto.total_fragmentos,
                },
                metadata_generacion={
                    "decision": "manual",
                    "modelo_usado": "manual-fallback",
                    "latencia_ms": latencia_llm_ms,
                    "llm_disponible": False,
                    "requiere_plantilla_manual": True,
                    "error_llm": str(exc),
                },
            )

        borrador = ""

        # 5. Aplicar plantilla institucional si existe para esta organización y decisión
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
            valores_reemplazo["decision"] = decision
            decision_formateada = decision.replace("_", " ").capitalize()
            valores_reemplazo["decision_formateada"] = decision_formateada
            valores_reemplazo["tipo_resolucion"] = decision
            valores_reemplazo["resolucion"] = decision_formateada
            valores_reemplazo["decision_texto"] = decision_formateada
            valores_reemplazo["motivo_rechazo"] = llm_data.get("aspectos_improcedentes") or llm_data.get("respuesta_formal", "")
            valores_reemplazo["motivos_rechazo"] = llm_data.get("aspectos_improcedentes") or llm_data.get("respuesta_formal", "")
            valores_reemplazo["justificacion"] = llm_data.get("respuesta_formal", "")
            valores_reemplazo["argumentos"] = llm_data.get("respuesta_formal", "")

            if "fundamento_normativo" not in valores_reemplazo or not valores_reemplazo["fundamento_normativo"]:
                fuentes = []
                if contexto:
                    for f in getattr(contexto, "fragmentos_normativos", []) or []:
                        meta = getattr(f, "metadata", {}) or {}
                        src = meta.get("document_source") or getattr(f, "fuente", "")
                        if src and src not in fuentes and src != "marco_normativo":
                            fuentes.append(src)
                valores_reemplazo["fundamento_normativo"] = (
                    ", ".join(fuentes) if fuentes else "la normativa legal vigente y las políticas institucionales"
                )
            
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
            f"latencia={latencia_llm_ms}ms, "
            f"chunks_contexto={contexto.total_fragmentos}"
        )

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
        cedula: Optional[str] = None,
        email: Optional[str] = None,
    ) -> ContextoNormativo:
        if not id_organizacion or not str(id_organizacion).strip():
            raise ValueError("El parámetro 'id_organizacion' es obligatorio para buscar contexto.")
        
        logger.info(
            f"Buscando contexto para PQR → org={id_organizacion}, área={area}, cedula={cedula}, email={email}"
        )
        return self.retriever.buscar_contexto(
            query=texto_pqr,
            id_organizacion=id_organizacion,
            id_marco_normativo=self.id_marco_normativo,
            area=area,
            tipo_solicitud=tipo_solicitud,
            external_reference=external_reference,
            tracking_number=tracking_number,
            cedula=cedula,
            email=email,
        )

    def _estimar_tokens(self, *textos: str) -> int:
        total_chars = sum(len(t) for t in textos if t)
        return max(1, total_chars // 4)
