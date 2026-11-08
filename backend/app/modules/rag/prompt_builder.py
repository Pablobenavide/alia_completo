import logging
from typing import Any, List, Optional, Set
from app.modules.compliance.pii_detector import (
    sanitizar_prompt_para_llm,
    verificar_prompt_sin_pii,
)

logger = logging.getLogger(__name__)

# Plantillas de Prompt
PROMPT_SISTEMA_TEMPLATE = """\
Eres un analista experto en atención y resolución jurídica y operativa de Peticiones, Quejas y Reclamos (PQR) corporativos.
Tus responsabilidades principales son:
1. Analizar la solicitud del usuario (PQR) contrastándola rigurosamente con el contexto normativo, interno y operativo proporcionado.
2. El contexto incluye:
   - Normativa legal nacional aplicable (Estatuto del Consumidor - Ley 1480 de 2011, Ley 1581 de 2012, Ley 1755 de 2015).
   - Políticas, manuales y reglamentos internos de la empresa (garantías, retracto, devoluciones, condiciones de entrega y tiempos de atención).
   - Datos del sistema empresarial (ERP, CRM y Facturación): historial del cliente, cuentas, compras, facturas, montos, medios de pago y estado de entrega.
3. Verificar siempre en los datos del sistema empresarial los hechos que alega el usuario (por ejemplo: si la compra existe, fecha para vigencia de garantía o retracto, estado del pago, medio de pago utilizado o estado del despacho/entrega).
4. Clasificar y resolver la solicitud definiendo con rigurosidad si es "procedente", "no_procedente" o "parcial" bajo los siguientes criterios obligatorios:
   - "no_procedente": Obligatorio cuando el usuario NO TIENE LA RAZÓN, sus pretensiones son infundadas, contrarias a la ley o a los reglamentos internos, los plazos de reclamación/garantía han caducado, o cuando la validación con los datos del sistema empresarial contradice o desmiente lo alegado por el usuario.
     ADVERTENCIA ESTRICTA: Responder con cortesía, explicar al usuario los motivos del rechazo, validar su historial en el sistema o empatizar con su situación NO convierte el caso en "parcial". Si la empresa no concede lo solicitado por el usuario, la decisión es OBLIGATORIAMENTE "no_procedente", NUNCA "parcial".
   - "procedente": Obligatorio cuando el usuario TIENE LA RAZÓN y la empresa accede en su totalidad a lo pretendido.
   - "parcial": Se aplica ÚNICA Y EXCLUSIVAMENTE cuando la PQR contiene dos o más pretensiones independientes y tras la validación se determina que al menos una pretensión sustantiva se concede favorablemente Y otra pretensión se rechaza. Si la PQR tiene una sola pretensión y el usuario no tiene la razón, o si todas las pretensiones son rechazadas, está PROHIBIDO calificarla como "parcial"; la decisión debe ser "no_procedente".
5. REGLAS ESTRICTAS DE REDACCIÓN DE CARA AL USUARIO (SERVICIO AL CLIENTE DE EXCELENCIA):
   - Redactar en un lenguaje claro, corporativo, formal y respetuoso.
   - PROHIBIDO TERMINANTEMENTE exponer en la respuesta formal fallas internas, limitaciones del sistema, prompts o ausencia de contexto.
     NUNCA uses frases como: "el contexto suministrado no incluye...", "no se suministró el reglamento...", "no es posible citar disposiciones específicas porque no fueron aportadas", "por falta de contexto", "el sistema no contiene", o similares.
   - Toda respuesta formal debe estar sustentada en los principios rectores de protección al consumidor (Ley 1480 de 2011 - Estatuto del Consumidor: calidad, idoneidad, garantía legal, deber de información y derecho a reclamar) y las políticas corporativas vigentes.
   - Si los registros en sistema presentan discrepancias con lo manifestado por el cliente (por ejemplo, si el producto o radicado registrado difiere), explicar con cordialidad los datos verificados en sistema e indicar de manera colaborativa los pasos a seguir (solicitar amablemente la factura física, comprobante o evidencias fotográficas para conciliar el caso), sin culpar al usuario ni emitir juicios descalificadores.
6. Basar tu respuesta en el contexto proporcionado. NO inventes hechos, compras inexistentes ni promesas no autorizadas.
7. Responder con la máxima eficiencia de tokens: sé preciso, devuelve ESTRICTAMENTE el objeto JSON requerido sin texto antes ni después.\
"""

PROMPT_SIN_CONTEXTO_TEMPLATE = """\
A continuación se presenta una Petición, Queja o Reclamo (PQR).

=== TEXTO DE LA PQR ===
{texto_pqr}

=== INSTRUCCIONES ===
Analiza la PQR basándote en los estándares de servicio al cliente y los principios de protección al consumidor (Ley 1480 de 2011).
Si la solicitud es claramente improcedente, extemporánea o infundada, califícala como "no_procedente".
Si no se tienen elementos suficientes pero se escala, clasifícala coherentemente sin usar "parcial" a menos que concurran pretensiones divididas.
PROHIBIDO indicar al usuario que faltó contexto o que el sistema tiene limitaciones.
Devuelve ESTRICTAMENTE un objeto JSON con la siguiente estructura:
{{
    "decision": "procedente" | "no_procedente" | "parcial",
    "resumen_reclamacion": "Breve resumen de la PQR.",
    "respuesta_formal": "Respuesta corporativa formal indicando la recepción de la solicitud, el compromiso de la compañía con la calidad conforme a la Ley 1480 de 2011 y las acciones que se adelantarán para verificar y gestionar su caso.",
    "accion_solucion": "El caso ha sido remitido para gestión prioritaria y revisión manual detallada.",
    "aspectos_procedentes": "",
    "aspectos_improcedentes": ""
}}
"""

PROMPT_USUARIO_TEMPLATE = """\
A continuación se presenta una PQR de un usuario, junto con el reglamento nacional, reglamento interno y la información operativa de la base de datos empresarial de la compañía.

=== TEXTO DE LA PQR ===
{texto_pqr}

=== CONTEXTO (REGLAMENTO NACIONAL, REGLAMENTO INTERNO Y DATOS DEL SISTEMA EMPRESARIAL) ===
{contexto_texto}

=== INSTRUCCIONES DE ANÁLISIS Y CLASIFICACIÓN ===
1. Analiza los hechos expuestos en la PQR y compáralos con el reglamento interno, la ley nacional y la información del sistema empresarial.
2. Si el usuario reclama sobre una compra, factura, medio de pago, garantía, entrega o cuenta, contrasta con los datos registrados en el sistema empresarial para verificar la veracidad y estado de la operación.
3. Reglas estrictas para determinar el campo "decision":
   - "no_procedente": Si el usuario NO TIENE LA RAZÓN, sus pretensiones no proceden según los reglamentos o la ley, los tiempos de garantía/devolución vencieron, o las evidencias del sistema contradicen sus afirmaciones. NUNCA marques "parcial" por el simple hecho de darle una respuesta educada o explicarle las razones del rechazo. Si no se concede lo solicitado, la decisión es "no_procedente". En este caso: deja "aspectos_procedentes": "" y detalla en "aspectos_improcedentes" los motivos de rechazo.
   - "procedente": Si el usuario TIENE LA RAZÓN y se accede totalmente a su reclamación. Deja "aspectos_improcedentes": "".
   - "parcial": ÚNICA Y EXCLUSIVAMENTE si el usuario formuló múltiples pretensiones independientes y se accede a una(s) y se rechaza(n) otra(s). PROHIBIDO usar "parcial" cuando el usuario no tiene la razón o cuando no se accede a ninguna pretensión material.
4. Reglas estrictas de redacción de cara al cliente:
   - NUNCA incluyas en "respuesta_formal" meta-comentarios sobre el sistema ni frases como "el contexto no incluye...", "no es posible citar normas porque no se suministraron", etc.
   - Sustenta siempre la decisión formal en la Ley 1480 de 2011 (Estatuto del Consumidor), las políticas internas de la compañía y los datos validados en sistema.
   - Si se requiere verificar información adicional con el cliente (por ejemplo, factura o comprobante), solicítala de forma respetuosa y colaborativa.
Devuelve ESTRICTAMENTE un objeto JSON válido con la siguiente estructura (NO agregues texto fuera del JSON):

{{
    "decision": "procedente" | "no_procedente" | "parcial",
    "resumen_reclamacion": "Breve resumen de los hechos y pretensiones del usuario.",
    "respuesta_formal": "Explicación clara y formal de la decisión tomada para el cliente, citando el reglamento interno, las normas aplicables de protección al consumidor (Ley 1480 de 2011) y la validación en sistema, sin meta-comentarios sobre limitaciones internas.",
    "accion_solucion": "Qué acciones tomará la empresa para solucionar el caso (o por qué no se tomarán).",
    "aspectos_procedentes": "Solo si la decisión es 'parcial': describe qué aspectos específicos sí se aceptan.",
    "aspectos_improcedentes": "Solo si la decisión es 'parcial': describe qué aspectos específicos se rechazan."
}}
"""

class PromptBuilder:
    """Ensamblador de prompts con sanitización PII garantizada y aislamiento estricto multiorganización."""

    def __init__(self, max_tokens_contexto: int = 3000) -> None:
        self.max_tokens_contexto = max_tokens_contexto

    def construir_prompt_sistema(self) -> str:
        return PROMPT_SISTEMA_TEMPLATE

    def validar_aislamiento_organizacion(
        self,
        contexto_normativo: Any,
        id_organizacion: Optional[str] = None,
    ) -> None:
        """
        HU-21 Criterio de Aceptación 2:
        Garantiza que el prompt NUNCA combine normativa de más de una organización.
        Si se detectan fragmentos pertenecientes a diferentes organizaciones o discrepantes
        con id_organizacion, lanza ValueError para prevenir contaminación cruzada de tenants.
        """
        if not contexto_normativo or not getattr(contexto_normativo, "hay_contexto", False):
            return

        todos_fragmentos = []
        if hasattr(contexto_normativo, "fragmentos_normativos"):
            todos_fragmentos.extend(contexto_normativo.fragmentos_normativos or [])
        if hasattr(contexto_normativo, "fragmentos_internos"):
            todos_fragmentos.extend(contexto_normativo.fragmentos_internos or [])
        if hasattr(contexto_normativo, "fragmentos_empresariales"):
            todos_fragmentos.extend(contexto_normativo.fragmentos_empresariales or [])

        orgs_detectadas: Set[str] = set()

        for frag in todos_fragmentos:
            metadata = getattr(frag, "metadata", {}) or {}
            org_id = metadata.get("id_organizacion")
            if org_id is not None:
                org_str = str(org_id).strip()
                if org_str and org_str.lower() not in ("global", "marco_global", "sic"):
                    orgs_detectadas.add(org_str)

        # Regla: Nunca combinar normativa de más de una organización
        if len(orgs_detectadas) > 1:
            orgs_str = ", ".join(sorted(orgs_detectadas))
            logger.error(
                f"[Aislamiento Multitenant] Intento de ensamblar prompt combinando múltiples orgs: {orgs_str}"
            )
            raise ValueError(
                f"Violación de aislamiento multiorganización: El prompt nunca combina normativa de más "
                f"de una organización. Se detectaron fragmentos de: {orgs_str}"
            )

        # Regla: Si se especifica una organización, ningún fragmento puede pertenecer a otra
        if id_organizacion is not None and str(id_organizacion).strip():
            target_org = str(id_organizacion).strip()
            for org in orgs_detectadas:
                if org != target_org:
                    logger.error(
                        f"[Aislamiento Multitenant] Fragmento de organización '{org}' no coincide con '{target_org}'"
                    )
                    raise ValueError(
                        f"Violación de aislamiento multiorganización: El contexto contiene fragmentos de la "
                        f"organización '{org}', los cuales no coinciden con la organización solicitada '{target_org}'."
                    )

    def formatear_contexto_eficiente(
        self,
        contexto_normativo: Any,
        max_tokens: Optional[int] = None,
    ) -> str:
        """
        Diseña el contexto combinando normativa interna y legal de forma eficiente en tokens.
        - Segmenta claramente en secciones estructuradas.
        - Sanitiza cada fragmento para evitar fugas de PII.
        - Trunca o compacta si excede el límite de tokens para optimizar costos de API.
        """
        if not contexto_normativo or not getattr(contexto_normativo, "hay_contexto", False):
            return "No se encontró contexto específico."

        max_tok = max_tokens or self.max_tokens_contexto
        partes: List[str] = []

        # 1. Normativa Legal Aplicable (Reglamento Nacional)
        fragmentos_legales = getattr(contexto_normativo, "fragmentos_normativos", []) or []
        if fragmentos_legales:
            partes.append("=== NORMATIVA LEGAL APLICABLE ===")
            for frag in fragmentos_legales:
                fuente = getattr(frag, "fuente", None)
                if not fuente or fuente == "marco_normativo":
                    metadata = getattr(frag, "metadata", {}) or {}
                    fuente = metadata.get("document_source", "Reglamento Nacional")
                score = getattr(frag, "score", None)
                score_str = f" (Relevancia: {score:.2f})" if isinstance(score, (int, float)) else ""
                texto = sanitizar_prompt_para_llm(getattr(frag, "texto", "")).strip()
                if texto:
                    partes.append(f"[Reglamento Nacional - Fuente Legal: {fuente}]{score_str}\n{texto}\n")

        # 2. Documentación y Políticas Internas de la Organización (Reglamento Interno)
        fragmentos_internos = getattr(contexto_normativo, "fragmentos_internos", []) or []
        if fragmentos_internos:
            partes.append("=== DOCUMENTACIÓN INTERNA DE LA ORGANIZACIÓN ===")
            for frag in fragmentos_internos:
                metadata = getattr(frag, "metadata", {}) or {}
                fuente = metadata.get("document_source") or metadata.get("nombre_archivo") or getattr(frag, "fuente", "Reglamento Interno")
                score = getattr(frag, "score", None)
                score_str = f" (Relevancia: {score:.2f})" if isinstance(score, (int, float)) else ""
                texto = sanitizar_prompt_para_llm(getattr(frag, "texto", "")).strip()
                if texto:
                    partes.append(f"[Reglamento Interno: {fuente}]{score_str}\n{texto}\n")

        # 3. Datos Operativos / Empresariales (Base de datos relacional de la empresa)
        fragmentos_emp = getattr(contexto_normativo, "fragmentos_empresariales", []) or []
        if fragmentos_emp:
            partes.append("=== DATOS OPERATIVOS DEL SISTEMA EMPRESARIAL ===")
            for frag in fragmentos_emp:
                fuente = getattr(frag, "fuente", "Sistema Empresarial")
                texto = sanitizar_prompt_para_llm(getattr(frag, "texto", "")).strip()
                if texto:
                    partes.append(f"[Dato Empresarial - {fuente}]\n{texto}\n")

        contexto_completo = "\n".join(partes).strip()
        if not contexto_completo:
            return "No se encontró contexto específico."

        # Control de tokens (estimación 1 token ≈ 4 caracteres en español)
        max_chars = max_tok * 4
        if len(contexto_completo) > max_chars:
            logger.warning(
                f"[PromptBuilder] Contexto recortado por presupuesto de tokens: "
                f"{len(contexto_completo)} chars > {max_chars} chars ({max_tok} tokens)."
            )
            contexto_completo = contexto_completo[:max_chars] + "\n[... Contexto truncado por límite de tokens ...]"

        return contexto_completo

    def construir_prompt_usuario(
        self,
        texto_pqr: str,
        contexto_normativo: Any,
        id_organizacion: Optional[str] = None,
    ) -> str:
        """
        HU-21: Ensambla el prompt de usuario garantizando:
        1. Criterio 1: El prompt ensamblado nunca contiene texto sin pasar por el filtro de anonimización (HU-19).
        2. Criterio 2: El prompt nunca combina normativa de más de una organización.
        3. Eficiencia de tokens en la combinación de normativa legal e interna.
        """
        # Tarea 1: Invocar filtro de anonimización antes de ensamblar el prompt
        texto_pqr_limpio = sanitizar_prompt_para_llm(texto_pqr or "")

        # Si no hay contexto, usar plantilla estándar sin contexto
        if not contexto_normativo or not getattr(contexto_normativo, "hay_contexto", False):
            return self.construir_prompt_sin_contexto(texto_pqr_limpio)

        # Criterio 2: Validar aislamiento multiorganización estricto
        self.validar_aislamiento_organizacion(contexto_normativo, id_organizacion=id_organizacion)

        # Tarea 2: Formateo de contexto eficiente en tokens
        contexto_texto = self.formatear_contexto_eficiente(contexto_normativo)

        prompt_ensamblado = PROMPT_USUARIO_TEMPLATE.format(
            texto_pqr=texto_pqr_limpio,
            contexto_texto=contexto_texto,
        )

        # Criterio 1 Garantía Final: Re-sanitización y verificación estricta de todo el prompt ensamblado
        prompt_final = sanitizar_prompt_para_llm(prompt_ensamblado)
        es_limpio, hallazgos = verificar_prompt_sin_pii(prompt_final)
        if not es_limpio:
            logger.warning(
                f"[PromptBuilder] Hallazgos residuales en prompt ensamblado: {hallazgos}. Aplicando pase exhaustivo."
            )
            prompt_final = sanitizar_prompt_para_llm(prompt_final)

        return prompt_final

    def construir_prompt_sin_contexto(self, texto_pqr: str) -> str:
        """Construye el prompt de fallback cuando no hay contexto normativo."""
        texto_pqr_limpio = sanitizar_prompt_para_llm(texto_pqr or "")
        prompt_ensamblado = PROMPT_SIN_CONTEXTO_TEMPLATE.format(texto_pqr=texto_pqr_limpio)
        return sanitizar_prompt_para_llm(prompt_ensamblado)

    def estimar_tokens(self, *textos: str) -> int:
        """Estima los tokens para los textos proporcionados (1 token ≈ 4 caracteres en español)."""
        total_chars = sum(len(t) for t in textos if t)
        return max(1, total_chars // 4)
