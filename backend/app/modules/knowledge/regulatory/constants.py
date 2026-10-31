DEPARTMENT_CODES = {
    "SIC-PC": "Delegatura para la Protección del Consumidor",
    "SIC-PDP": "Delegatura para la Protección de Datos Personales",
    "SIC-COM": "Delegatura para la Protección de la Competencia",
    "SIC-PI": "Delegatura para la Propiedad Industrial",
    "SIC-GEN": "Normativa General / Transversal",
}

TICKET_TYPES = {
    "peticion": "Solicitud de información o actuación administrativa",
    "queja": "Manifestación de inconformidad con un servicio o producto",
    "reclamo": "Exigencia del consumidor para que se cumpla una obligación",
    "denuncia": "Reporte de conducta irregular o práctica ilegal",
    "sugerencia": "Propuesta de mejora en servicios o procesos",
}

DOCUMENT_TYPES = {
    "legal_externo": "Normativa legal externa (leyes, decretos, resoluciones SIC)",
    "interno": "Documento normativo interno de la organización",
}

NORMA_TYPES = {
    "ley": "Ley expedida por el Congreso de la República",
    "decreto": "Decreto expedido por el Gobierno Nacional",
    "resolucion": "Resolución expedida por la SIC",
    "circular": "Circular expedida por la SIC",
}

REQUIRED_METADATA_FIELDS = [
    "id_marco_normativo",
    "tipo_documento",
    "department_code",
    "ticket_type",
    "document_source",
]

CHUNK_SIZE = 1024
CHUNK_OVERLAP = 200
