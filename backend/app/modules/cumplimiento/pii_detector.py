from presidio_analyzer import AnalyzerEngine, PatternRecognizer, Pattern
from presidio_analyzer.nlp_engine import NlpEngineProvider
from presidio_anonymizer import AnonymizerEngine

# Configura Presidio para que use el modelo de español, no el de inglés por defecto
_configuracion = {
    "nlp_engine_name": "spacy",
    "models": [{"lang_code": "es", "model_name": "es_core_news_md"}],
}
_proveedor = NlpEngineProvider(nlp_configuration=_configuracion)
_motor_nlp = _proveedor.create_engine()

_analyzer = AnalyzerEngine(nlp_engine=_motor_nlp, supported_languages=["es"])

# Reconocedor propio: cedula
_patron_cedula = Pattern(
    name="cedula_colombiana",
    regex=r"\b\d{1,3}(?:\.\d{3}){1,3}\b|\b\d{6,10}\b",
    score=0.6,
)
_reconocedor_cedula = PatternRecognizer(
    supported_entity="CEDULA_COLOMBIANA",
    patterns=[_patron_cedula],
    supported_language="es",
)
_analyzer.registry.add_recognizer(_reconocedor_cedula)

_anonymizer = AnonymizerEngine()

# Entidades que SIEMPRE se enmascaran antes de llegar al LLM
_ENTIDADES_A_DETECTAR = [
    "PERSON",
    "EMAIL_ADDRESS",
    "PHONE_NUMBER",
    "LOCATION",
    "CEDULA_COLOMBIANA",
]


def anonimizar_texto(texto: str) -> str:
    resultados = _analyzer.analyze(
        text=texto,
        language="es",
        entities=_ENTIDADES_A_DETECTAR,
    )
    resultado_anonimizado = _anonymizer.anonymize(text=texto, analyzer_results=resultados)
    return resultado_anonimizado.text

