"""Módulo de Cumplimiento Normativo - Detección y Anonimización de Datos Personales."""

from dataclasses import dataclass, field
import logging
import re
from typing import Any, Dict, List, Optional, Set, Tuple

logger = logging.getLogger(__name__)

# 1. Definición de Marcadores Genéricos y Categorías Ley 1581 de 2012

MARCADOR_CEDULA = "<CEDULA_COLOMBIANA>"
MARCADOR_TELEFONO = "<PHONE_NUMBER>"
MARCADOR_EMAIL = "<EMAIL_ADDRESS>"
MARCADOR_DIRECCION = "<DIRECCION_COLOMBIANA>"
MARCADOR_TARJETA = "<TARJETA_CREDITO>"
MARCADOR_CUENTA = "<CUENTA_BANCARIA>"
MARCADOR_NIT = "<NIT_COLOMBIANO>"
MARCADOR_PERSONA = "<PERSON>"
MARCADOR_UBICACION = "<LOCATION>"

MARCADOR_SENSIBLE_BLOQUEADO = "[DATO_SENSIBLE_BLOQUEADO]"

# Categorías sensibles según Artículo 5 de la Ley 1581 de 2012
CATEGORIAS_SENSIBLES = {
    "SALUD": "[DATO_SENSIBLE_BLOQUEADO: SALUD]",
    "ORIENTACION_SEXUAL": "[DATO_SENSIBLE_BLOQUEADO: ORIENTACION_SEXUAL]",
    "RELIGION_FILOSOFIA": "[DATO_SENSIBLE_BLOQUEADO: RELIGION]",
    "POLITICA_SINDICAL": "[DATO_SENSIBLE_BLOQUEADO: POLITICA_SINDICAL]",
    "BIOMETRICO": "[DATO_SENSIBLE_BLOQUEADO: BIOMETRICO]",
    "ORIGEN_RACIAL_ETNICO": "[DATO_SENSIBLE_BLOQUEADO: ORIGEN_RACIAL_ETNICO]",
}

# 2. Patrones Regex Especializados para Datos Personales Colombianos

# Cédulas de Ciudadanía, Extranjería, Tarjetas de Identidad y Pasaportes
PATRONES_DOCUMENTO_COLOMBIA = [
    # Cédula con prefijo explícito (CC, C.C., Cédula, etc.)
    re.compile(
        r"(?i)\b(?:c\.?c\.?|c[eé]dula(?:\s+de\s+ciudadan[ií]a)?|identificaci[oó]n|doc(?:umento)?)\s*(?:no\.?|n[uú]mero)?\s*[:#]?\s*(\d{1,3}(?:\.\d{3}){1,3}|\d{6,10})\b"
    ),
    # Cédula de Extranjería
    re.compile(
        r"(?i)\b(?:c\.?e\.?|c[eé]dula\s+de\s+extranjer[ií]a)\s*(?:no\.?|n[uú]mero)?\s*[:#]?\s*(\d{5,9})\b"
    ),
    # Tarjeta de Identidad
    re.compile(
        r"(?i)\b(?:t\.?i\.?|tarjeta\s+de\s+identidad)\s*(?:no\.?|n[uú]mero)?\s*[:#]?\s*(\d{10,11})\b"
    ),
    # Pasaporte colombiano
    re.compile(
        r"(?i)\b(?:pasaporte)\s*(?:no\.?|n[uú]mero)?\s*[:#]?\s*([a-zA-Z]{1,3}\d{6,9})\b"
    ),
    # Cédula con puntos separadores de miles estándar (ej. 1.020.304.050 o 79.123.456)
    re.compile(r"\b\d{1,3}(?:\.\d{3}){1,3}\b"),
    # Cédula número aislado de 6 a 10 dígitos
    re.compile(r"\b\d{6,10}\b"),
]

# NIT Colombiano con o sin dígito de verificación
PATRONES_NIT_COLOMBIA = [
    re.compile(r"(?i)\b(?:nit:?\s*)?\d{1,3}(?:\.\d{3}){2,3}-\d\b"),
    re.compile(r"(?i)\b(?:nit:?\s*)\d{8,10}(?:-\d)?\b"),
]

# Teléfonos celulares y fijos colombianos
PATRONES_TELEFONO_COLOMBIA = [
    # Celular con prefijo internacional +57 o 57
    re.compile(r"(?i)\b(?:\+?57\s*)?3\d{2}[-.\s]?\d{3}[-.\s]?\d{4}\b"),
    # Celular formato estándar 10 dígitos iniciando con 3 (300-351)
    re.compile(r"\b3\d{9}\b"),
    # Celular con paréntesis ej: (+57) 310... o (310) 123...
    re.compile(r"\((?:\+?57|\d{3})\)\s*\d{3}[-.\s]?\d{4}\b"),
    # Fijos con nueva marcación nacional 601-608 (10 dígitos)
    re.compile(r"(?i)\b(?:\+?57\s*)?60[1-8][-.\s]?\d{3}[-.\s]?\d{4}\b"),
    re.compile(r"\b60[1-8]\d{7}\b"),
    # Fijo local de 7 dígitos con contexto de teléfono/contacto
    re.compile(
        r"(?i)\b(?:tel[eé]fono|tel|fijo|pbx|conmutador|contacto)\s*(?:no\.?|n[uú]mero)?\s*[:#]?\s*(\d{7})\b"
    ),
]

# Correos electrónicos estándar
PATRON_EMAIL = re.compile(
    r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b"
)

# Direcciones colombianas (nomenclatura urbana y rural oficial)
PATRONES_DIRECCION_COLOMBIA = [
    re.compile(
        r"(?i)\b(?:(?:avenida|av\.?|ave\.?|ac|ak)\s+)?(?:calle|cll?\.?|carrera|cra?\.?|kra?\.?|diagonal|diag\.?|dg\.?|transversal|trans\.?|tv\.?|circular|circ\.?)\s*\d{1,3}\s*[a-zA-Z]?\s*(?:bis)?\s*(?:sur|norte|este|oeste)?\s*(?:#|no\.?|n°|num\.?|-)\s*\d{1,3}\s*[a-zA-Z]?\s*(?:sur|norte|este|oeste)?(?:\s*(?:-|#)\s*\d{1,4})?(?:\s*(?:apto|apartamento|int|interior|casa|torre|bloque|mz|manzana|lote|piso)\.?\s*[\w\d]+)?\b"
    ),
]

# Datos financieros: Tarjetas de crédito/débito y Cuentas Bancarias
PATRONES_FINANCIEROS = [
    # Tarjeta de crédito (13 a 19 dígitos, comúnmente en grupos de 4)
    re.compile(r"\b(?:\d{4}[-\s]?){3}\d{4}\b"),
    re.compile(
        r"(?i)\b(?:tarjeta(?:\s+de\s+(?:cr[eé]dito|d[eé]bito))?|visa|mastercard|amex)\s*(?:no\.?|n[uú]mero)?\s*[:#]?\s*(\d{13,19})\b"
    ),
    # Cuentas bancarias
    re.compile(
        r"(?i)\b(?:cuenta(?:\s+de)?\s+(?:ahorros?|corriente)|cta\.?\s*(?:cte|ah)\.?|n[uú]mero\s+de\s+cuenta)\s*[:#]?\s*(\d{8,18})\b"
    ),
]

# 3. Patrones de Detección de Datos Sensibles (Ley 1581 de 2012 - Artículo 5)

PATRONES_SENSIBLES: Dict[str, List[re.Pattern]] = {
    "SALUD": [
        re.compile(
            r"(?i)\b(?:historia\s+cl[ií]nica|diagn[oó]stico\s+m[eé]dico|patolog[ií]a|tratamiento\s+m[eé]dico|incapacidad\s+m[eé]dica|tratamiento\s+psiqui[aá]trico|expediente\s+m[eé]dico)\b"
        ),
        re.compile(
            r"(?i)\b(?:VIH|sida|c[aá]ncer|depresi[oó]n\s+mayor|trastorno\s+bipolar|esquizofrenia|epilepsia|covid(?:-19)?|tuberculosis|leucemia|s[ií]filis|tumor\s+maligno)\b"
        ),
        re.compile(
            r"(?i)\b(?:fui\s+diagnosticad[oa]\s+con|tengo\s+(?:c[aá]ncer|vih|sida|diabetes|depresi[oó]n|leucemia)|mi\s+m[eé]dico\s+me\s+diagnostic[oó]|padezco\s+de)\s+[\w\s]{3,30}"
        ),
    ],
    "ORIENTACION_SEXUAL": [
        re.compile(
            r"(?i)\b(?:orientaci[oó]n\s+sexual|vida\s+sexual|identidad\s+de\s+g[eé]nero|condici[oó]n\s+sexual)\b"
        ),
        re.compile(
            r"(?i)\b(?:homosexual(?:idad)?|heterosexual|lesbiana|bisexual|transg[eé]nero|transexual|gay|no\s+binari[oa]|lgbtiq?\+?)\b"
        ),
    ],
    "RELIGION_FILOSOFIA": [
        re.compile(
            r"(?i)\b(?:convicci[oó]n(?:es)?\s+religiosa(?:s)?|creencia(?:s)?\s+religiosa(?:s)?|religi[oó]n|pertenencia\s+religiosa)\b"
        ),
        re.compile(
            r"(?i)\b(?:cat[oó]lic[oa]s?|cristian[oa]s?|evang[eé]lic[oa]s?|testig[oa]s?\s+de\s+jehov[aá]|jud[ií][oa]s?|musulm[aá]n(?:es)?|morm[oó]n(?:es)?|adventista|ate[oa]s?)\b"
        ),
    ],
    "POLITICA_SINDICAL": [
        re.compile(
            r"(?i)\b(?:afiliad[oa]\s+al\s+sindicato|agremiaci[oó]n\s+sindical|pertenezco\s+al\s+sindicato|militante\s+de(?:l)?|partido\s+pol[ií]tico|afiliaci[oó]n\s+pol[ií]tica)\b"
        ),
        re.compile(
            r"(?i)\b(?:partido\s+liberal|partido\s+conservador|centro\s+democr[aá]tico|pacto\s+hist[oó]rico|partido\s+de\s+la\s+u|cambio\s+radical|alianza\s+verde|sindicato\s+de\s+trabajadores|fecode|cut|sintrainquimia|sintra[\w]+)\b"
        ),
    ],
    "BIOMETRICO": [
        re.compile(
            r"(?i)\b(?:huella\s+dactilar|huella\s+digital|dato(?:s)?\s+biom[eé]trico(?:s)?|registro\s+biom[eé]trico|muestra\s+de\s+adn|patr[oó]n\s+de\s+iris|geometr[ií]a\s+facial)\b"
        ),
    ],
    "ORIGEN_RACIAL_ETNICO": [
        re.compile(
            r"(?i)\b(?:origen\s+racial|origen\s+[eé]tnico|comunidad\s+ind[ií]gena|pueblo\s+ind[ií]gena|comunidad\s+afrodescendiente|poblaci[oó]n\s+raizal|poblaci[oó]n\s+palenquera)\b"
        ),
        re.compile(
            r"(?i)\b(?:afrocolombian[oa]s?|afrodescendiente|ind[ií]gena|raizal(?:es)?|palenquer[oa]s?|comunidad\s+wayuu|comunidad\s+embera|resguardo\s+ind[ií]gena)\b"
        ),
    ],
}

# 4. Estructuras de Resultado Auditable

@dataclass
class ResultadoAnonimizacion:
    texto_sanitizado: str
    datos_personales_detectados: List[str] = field(default_factory=list)
    datos_sensibles_detectados: List[str] = field(default_factory=list)
    tiene_datos_personales: bool = False
    tiene_datos_sensibles: bool = False
    bloqueado_por_datos_sensibles: bool = False
    total_coincidencias: int = 0
    detalles: Dict[str, Any] = field(default_factory=dict)

# 5. Inicialización Lazy de Motores Presidio (NLP SpaCy)

_analyzer_instance = None
_anonymizer_instance = None

def _get_analyzer():
    """Inicializa Presidio AnalyzerEngine de forma perezosa para optimizar arranque y pruebas."""
    global _analyzer_instance
    if _analyzer_instance is None:
        try:
            from presidio_analyzer import AnalyzerEngine, PatternRecognizer, Pattern
            from presidio_analyzer.nlp_engine import NlpEngineProvider

            configuracion = {
                "nlp_engine_name": "spacy",
                "models": [{"lang_code": "es", "model_name": "es_core_news_md"}],
            }
            proveedor = NlpEngineProvider(nlp_configuration=configuracion)
            motor_nlp = proveedor.create_engine()
            analyzer = AnalyzerEngine(nlp_engine=motor_nlp, supported_languages=["es"])

            # Reconocedor de Cédula Colombiana
            patron_cedula = Pattern(
                name="cedula_colombiana",
                regex=r"\b\d{1,3}(?:\.\d{3}){1,3}\b|\b\d{6,10}\b",
                score=0.6,
            )
            reconocedor_cedula = PatternRecognizer(
                supported_entity="CEDULA_COLOMBIANA",
                patterns=[patron_cedula],
                supported_language="es",
            )
            analyzer.registry.add_recognizer(reconocedor_cedula)

            # Reconocedor de Teléfono Colombiano
            patron_tel = Pattern(
                name="telefono_colombiano",
                regex=r"\b(?:\+?57\s*)?3\d{2}[-.\s]?\d{3}[-.\s]?\d{4}\b|\b60[1-8][-.\s]?\d{3}[-.\s]?\d{4}\b",
                score=0.85,
            )
            reconocedor_tel = PatternRecognizer(
                supported_entity="PHONE_NUMBER",
                patterns=[patron_tel],
                supported_language="es",
            )
            analyzer.registry.add_recognizer(reconocedor_tel)

            _analyzer_instance = analyzer
        except Exception as e:
            logger.error(
                f"[Cumplimiento] Error inicializando Presidio Analyzer: {e}. "
                f"Se activará el motor de regex de respaldo para fail-safe."
            )
            _analyzer_instance = False
    return _analyzer_instance

def _get_anonymizer():
    """Inicializa Presidio AnonymizerEngine de forma perezosa."""
    global _anonymizer_instance
    if _anonymizer_instance is None:
        try:
            from presidio_anonymizer import AnonymizerEngine
            _anonymizer_instance = AnonymizerEngine()
        except Exception as e:
            logger.error(f"[Cumplimiento] Error inicializando Presidio Anonymizer: {e}")
            _anonymizer_instance = False
    return _anonymizer_instance

# 6. Motor de Detección y Anonimización / Bloqueo

def detectar_y_anonimizar_pqr(texto: str) -> ResultadoAnonimizacion:
    """Aplica el filtro normativo de la Ley 1581 de 2012 sobre el texto recibido:."""
    if not texto or not isinstance(texto, str):
        return ResultadoAnonimizacion(
            texto_sanitizado="",
            tiene_datos_personales=False,
            tiene_datos_sensibles=False,
            bloqueado_por_datos_sensibles=False,
        )

    datos_personales: List[str] = []
    datos_sensibles: List[str] = []
    detalles: Dict[str, Any] = {"conteo": {}}
    texto_actual = texto

    try:
        # Paso 1: Detección y Bloqueo Explícito de Datos de Categoría Sensible
        # (Art. 5 Ley 1581 de 2012)
        for categoria, patrones in PATRONES_SENSIBLES.items():
            for patron in patrones:
                coincidencias = patron.findall(texto_actual)
                if coincidencias:
                    marcador = CATEGORIAS_SENSIBLES.get(categoria, MARCADOR_SENSIBLE_BLOQUEADO)
                    texto_actual = patron.sub(marcador, texto_actual)
                    if categoria not in datos_sensibles:
                        datos_sensibles.append(categoria)
                    detalles["conteo"][f"sensible_{categoria}"] = (
                        detalles["conteo"].get(f"sensible_{categoria}", 0) + len(coincidencias)
                    )

        # Paso 2: Detección y Reemplazo por Marcador Genérico de Datos Personales
        # (Cédulas, NITs, Teléfonos, Emails, Direcciones, Cuentas, Tarjetas)

        # A) Cuentas Bancarias y Tarjetas
        for patron in PATRONES_FINANCIEROS:
            coincidencias = patron.findall(texto_actual)
            if coincidencias:
                texto_actual = patron.sub(MARCADOR_TARJETA, texto_actual)
                if "TARJETA_O_CUENTA" not in datos_personales:
                    datos_personales.append("TARJETA_O_CUENTA")
                detalles["conteo"]["financiero"] = (
                    detalles["conteo"].get("financiero", 0) + len(coincidencias)
                )

        # B) Direcciones Colombianas
        for patron in PATRONES_DIRECCION_COLOMBIA:
            coincidencias = patron.findall(texto_actual)
            if coincidencias:
                texto_actual = patron.sub(MARCADOR_DIRECCION, texto_actual)
                if "DIRECCION_COLOMBIANA" not in datos_personales:
                    datos_personales.append("DIRECCION_COLOMBIANA")
                detalles["conteo"]["direccion"] = (
                    detalles["conteo"].get("direccion", 0) + len(coincidencias)
                )

        # C) NITs Colombianos
        for patron in PATRONES_NIT_COLOMBIA:
            coincidencias = patron.findall(texto_actual)
            if coincidencias:
                texto_actual = patron.sub(MARCADOR_NIT, texto_actual)
                if "NIT_COLOMBIANO" not in datos_personales:
                    datos_personales.append("NIT_COLOMBIANO")
                detalles["conteo"]["nit"] = (
                    detalles["conteo"].get("nit", 0) + len(coincidencias)
                )

        # D) Teléfonos Colombianos
        for patron in PATRONES_TELEFONO_COLOMBIA:
            coincidencias = patron.findall(texto_actual)
            if coincidencias:
                texto_actual = patron.sub(MARCADOR_TELEFONO, texto_actual)
                if "PHONE_NUMBER" not in datos_personales:
                    datos_personales.append("PHONE_NUMBER")
                detalles["conteo"]["telefono"] = (
                    detalles["conteo"].get("telefono", 0) + len(coincidencias)
                )

        # E) Correos Electrónicos
        coincidencias_email = PATRON_EMAIL.findall(texto_actual)
        if coincidencias_email:
            texto_actual = PATRON_EMAIL.sub(MARCADOR_EMAIL, texto_actual)
            if "EMAIL_ADDRESS" not in datos_personales:
                datos_personales.append("EMAIL_ADDRESS")
            detalles["conteo"]["email"] = len(coincidencias_email)

        # F) Cédulas y Documentos de Identidad Colombiana
        for patron in PATRONES_DOCUMENTO_COLOMBIA:
            coincidencias = patron.findall(texto_actual)
            if coincidencias:
                texto_actual = patron.sub(MARCADOR_CEDULA, texto_actual)
                if "CEDULA_COLOMBIANA" not in datos_personales:
                    datos_personales.append("CEDULA_COLOMBIANA")
                detalles["conteo"]["cedula"] = (
                    detalles["conteo"].get("cedula", 0) + len(coincidencias)
                )

        # Paso 3: Presidio Analyzer / Anonymizer para Reconocimiento NER (PERSON / LOCATION)
        analyzer = _get_analyzer()
        anonymizer = _get_anonymizer()

        if analyzer and anonymizer:
            try:
                entidades_presidio = [
                    "PERSON",
                    "LOCATION",
                    "EMAIL_ADDRESS",
                    "PHONE_NUMBER",
                    "CEDULA_COLOMBIANA",
                ]
                resultados_presidio = analyzer.analyze(
                    text=texto_actual,
                    language="es",
                    entities=entidades_presidio,
                )
                if resultados_presidio:
                    # Evitar que Presidio intente enmascarar dentro de marcadores ya existentes
                    spans_marcadores = [
                        (m.start(), m.end())
                        for m in re.finditer(
                            r"<[A-Za-z0-9_]+>|\[[A-Za-z0-9_:\s]+\]", texto_actual
                        )
                    ]

                    def se_solapa(start: int, end: int) -> bool:
                        return any(not (end <= s or start >= e) for s, e in spans_marcadores)

                    resultados_validos = [
                        r for r in resultados_presidio
                        if not se_solapa(r.start, r.end)
                        and texto_actual[r.start:r.end].strip().lower() not in {
                            "documentacion", "documentación", "organizacion", "organización",
                            "peticion", "petición", "reclamo", "reclamos", "reclamacion", "reclamación",
                            "solicitud", "instrucciones", "normativa", "politicas", "políticas",
                            "garantias", "garantías",
                        }
                    ]

                    if resultados_validos:
                        anonymized_res = anonymizer.anonymize(
                            text=texto_actual,
                            analyzer_results=resultados_validos,
                        )
                        texto_actual = anonymized_res.text
                        for r in resultados_validos:
                            if r.entity_type not in datos_personales:
                                datos_personales.append(r.entity_type)
                            detalles["conteo"][r.entity_type] = (
                                detalles["conteo"].get(r.entity_type, 0) + 1
                            )
            except Exception as ex_presidio:
                logger.warning(
                    f"[Cumplimiento] Advertencia en pase Presidio: {ex_presidio}. "
                    f"Se conservan filtros de patrones regex aplicados."
                )

        # Paso 4: Limpieza secundaria de nombres de presentación habituales
        # (ej: "Mi nombre es Carlos Pérez", "Yo, Carlos Pérez...")
        patron_nombre_intro = re.compile(
            r"(?i)\b(?:mi\s+nombre\s+es|yo,\s+|atentamente:?\s*|cordialmente:?\s*|solicitante:?\s*)\s*([A-ZÁÉÍÓÚÑ][a-záéíóúñ]+(?:\s+[A-ZÁÉÍÓÚÑ][a-záéíóúñ]+){1,3})\b"
        )
        for match in patron_nombre_intro.finditer(texto_actual):
            nombre = match.group(1)
            texto_actual = texto_actual.replace(nombre, MARCADOR_PERSONA)
            if "PERSON" not in datos_personales:
                datos_personales.append("PERSON")

        tiene_sensibles = len(datos_sensibles) > 0
        tiene_personales = len(datos_personales) > 0
        total = sum(detalles["conteo"].values())

        return ResultadoAnonimizacion(
            texto_sanitizado=texto_actual,
            datos_personales_detectados=datos_personales,
            datos_sensibles_detectados=datos_sensibles,
            tiene_datos_personales=tiene_personales,
            tiene_datos_sensibles=tiene_sensibles,
            bloqueado_por_datos_sensibles=tiene_sensibles,
            total_coincidencias=total,
            detalles=detalles,
        )

    except Exception as e:
        # Regla dura arquitectónica: Comportamiento fail-safe (nunca dejar pasar datos sin revisar)
        logger.error(
            f"[Cumplimiento] FALLO CRÍTICO en filtro de PII (fail-safe activado): {e}",
            exc_info=True,
        )
        return ResultadoAnonimizacion(
            texto_sanitizado="[CONTENIDO_BLOQUEADO_POR_SEGURIDAD_CUMPLIMIENTO_LEY_1581]",
            datos_personales_detectados=["ERROR_FILTRO"],
            datos_sensibles_detectados=["ERROR_FILTRO"],
            tiene_datos_personales=True,
            tiene_datos_sensibles=True,
            bloqueado_por_datos_sensibles=True,
            total_coincidencias=1,
            detalles={"error": str(e)},
        )

def anonimizar_texto(texto: str) -> str:
    """Función de compatibilidad con módulos existentes."""
    return detectar_y_anonimizar_pqr(texto).texto_sanitizado

# 7. Verificación y Sanitización Garantizada de Prompts antes del LLM

def sanitizar_prompt_para_llm(prompt: str) -> str:
    """Garantía de Criterio de Aceptación:."""
    if not prompt or not isinstance(prompt, str):
        return ""
    resultado = detectar_y_anonimizar_pqr(prompt)
    return resultado.texto_sanitizado

def verificar_prompt_sin_pii(prompt: str) -> Tuple[bool, List[str]]:
    """Verifica si un prompt está completamente libre de coincidencias de patrones."""
    if not prompt:
        return True, []

    hallazgos = []

    # Verificar datos sensibles
    for categoria, patrones in PATRONES_SENSIBLES.items():
        for patron in patrones:
            if patron.search(prompt):
                hallazgos.append(f"SENSIBLE:{categoria}")

    # Verificar cédulas colombianas no enmascaradas
    for patron in PATRONES_DOCUMENTO_COLOMBIA:
        for match in patron.finditer(prompt):
            val = match.group(0)
            if not val.startswith("<") and not val.startswith("[") and len(val) >= 6:
                if val not in {"2026", "2025", "2024", "1000", "5000", "10000"}:
                    hallazgos.append(f"CEDULA:{val}")

    # Verificar teléfonos colombianos no enmascarados
    for patron in PATRONES_TELEFONO_COLOMBIA:
        for match in patron.finditer(prompt):
            val = match.group(0)
            if not val.startswith("<") and not val.startswith("["):
                hallazgos.append(f"TELEFONO:{val}")

    # Verificar emails
    for match in PATRON_EMAIL.finditer(prompt):
        val = match.group(0)
        if not val.startswith("<") and not val.startswith("["):
            hallazgos.append(f"EMAIL:{val}")

    es_limpio = len(hallazgos) == 0
    return es_limpio, hallazgos
