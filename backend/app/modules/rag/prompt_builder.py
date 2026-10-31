from typing import Any
from app.modules.compliance.pii_detector import sanitizar_prompt_para_llm

# Plantillas de Prompt
PROMPT_SISTEMA_TEMPLATE = """\
Eres un analista experto en atención a Peticiones, Quejas y Reclamos (PQR) corporativos.
Tus responsabilidades principales son:
1. Analizar la solicitud del usuario (PQR) contrastándola con el contexto proporcionado.
2. El contexto incluye TANTO la normativa legal aplicable COMO las políticas, manuales y reglamentos internos de la empresa. Debes basar tu decisión en ambas.
3. Clasificar y resolver la solicitud definiendo si es "procedente", "no_procedente" o "parcial".
4. Redactar tu análisis en un lenguaje claro, corporativo y amable para el usuario (servicio al cliente). Evita los tecnicismos jurídicos innecesarios, salvo términos como "validación en sistema" o aquellos requeridos para justificar la decisión.
5. Basar tu respuesta EXCLUSIVAMENTE en el contexto proporcionado. NO inventes reglas de la empresa ni asumas procedimientos que no estén en el contexto.\
"""

PROMPT_SIN_CONTEXTO_TEMPLATE = """\
A continuación se presenta una Petición, Queja o Reclamo (PQR).

=== TEXTO DE LA PQR ===
{texto_pqr}

=== ATENCIÓN ===
No se encontró contexto normativo ni interno específico aplicable para esta PQR en nuestra base de conocimientos.

=== INSTRUCCIONES ===
Analiza la PQR basándote en un criterio estándar de servicio al cliente.
Devuelve ESTRICTAMENTE un objeto JSON con la siguiente estructura:
{{
    "decision": "procedente",
    "resumen_reclamacion": "Breve resumen de la PQR.",
    "respuesta_formal": "Respuesta general indicando que el caso requiere revisión manual por falta de contexto.",
    "accion_solucion": "El caso ha sido escalado para revisión detallada.",
    "aspectos_procedentes": "",
    "aspectos_improcedentes": ""
}}
"""

class PromptBuilder:

    def __init__(self) -> None:
        pass

    def construir_prompt_sistema(self) -> str:
        return PROMPT_SISTEMA_TEMPLATE

    def construir_prompt_usuario(self, texto_pqr: str, contexto_normativo: Any) -> str:
        # HU-19: Sanitización garantizada antes de ensamblar el prompt
        texto_pqr_limpio = sanitizar_prompt_para_llm(texto_pqr)

        contexto_texto = "No se encontró contexto específico."
        if contexto_normativo and getattr(contexto_normativo, 'hay_contexto', False):
            if hasattr(contexto_normativo, 'texto_contexto_combinado'):
                contexto_texto = contexto_normativo.texto_contexto_combinado
            else:
                fragmentos = []
                if hasattr(contexto_normativo, 'fragmentos_normativos'):
                    for frag in contexto_normativo.fragmentos_normativos:
                        fuente = getattr(frag, 'fuente', 'Desconocida')
                        texto = getattr(frag, 'texto', '')
                        fragmentos.append(f"[Normativa Legal: {fuente}]\n{texto}\n")
                        
                if hasattr(contexto_normativo, 'fragmentos_internos'):
                    for frag in contexto_normativo.fragmentos_internos:
                        fuente = getattr(frag, 'fuente', 'Desconocida')
                        texto = getattr(frag, 'texto', '')
                        fragmentos.append(f"[Documento Interno Empresa: {fuente}]\n{texto}\n")
                        
                contexto_texto = "\n".join(fragmentos)
        else:
            return self.construir_prompt_sin_contexto(texto_pqr_limpio)

        return f"""A continuación se presenta una PQR de un usuario y el contexto interno y legal aplicable recuperado de la base de conocimientos.

=== TEXTO DE LA PQR ===
{texto_pqr_limpio}

=== CONTEXTO (POLÍTICAS INTERNAS Y NORMATIVA LEGAL) ===
{contexto_texto.strip()}

=== INSTRUCCIONES ===
Analiza los hechos expuestos en la PQR y compáralos con el contexto (reglamento interno y ley).
Luego, toma una decisión y redacta los argumentos que se usarán en la carta de respuesta.
Devuelve ESTRICTAMENTE un objeto JSON válido con la siguiente estructura (NO agregues texto fuera del JSON):

{{
    "decision": "procedente" | "no_procedente" | "parcial",
    "resumen_reclamacion": "Breve resumen de los hechos y pretensiones del usuario.",
    "respuesta_formal": "Explicación clara de la decisión tomada, citando las políticas internas o leyes si es necesario.",
    "accion_solucion": "Qué acciones tomará la empresa para solucionar el caso (o por qué no se tomarán).",
    "aspectos_procedentes": "Solo si la decisión es 'parcial': describe qué aspectos específicos sí se aceptan.",
    "aspectos_improcedentes": "Solo si la decisión es 'parcial': describe qué aspectos específicos se rechazan."
}}
"""

    def construir_prompt_sin_contexto(self, texto_pqr: str) -> str:
        texto_pqr_limpio = sanitizar_prompt_para_llm(texto_pqr)
        return PROMPT_SIN_CONTEXTO_TEMPLATE.format(texto_pqr=texto_pqr_limpio)
