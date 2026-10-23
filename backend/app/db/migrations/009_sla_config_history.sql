-- Migración 009: Historial de parametrización de términos de respuesta (SLA) y ampliación de tipos según Ley 1755 de 2015

ALTER TABLE sla_config DROP CONSTRAINT IF EXISTS sla_config_ticket_type_check;

ALTER TABLE sla_config ADD CONSTRAINT sla_config_ticket_type_check
    CHECK (ticket_type IN (
        'PETITION', 'COMPLAINT', 'CLAIM', 'SUGGESTION', 'INFORMATION', 'CONSULTATION',
        'peticion', 'queja', 'reclamo', 'sugerencia', 'solicitud', 'consulta', 'informacion'
    ));

CREATE TABLE IF NOT EXISTS sla_config_history (
    id_historial UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    id_organizacion UUID NOT NULL REFERENCES organizacion(id_organizacion) ON DELETE CASCADE,
    ticket_type TEXT NOT NULL,
    dias_anterior INT NULL,
    dias_nuevo INT NOT NULL CHECK (dias_nuevo > 0),
    modificado_por UUID NOT NULL REFERENCES usuario_sistema(id_user) ON DELETE RESTRICT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS idx_sla_history_org ON sla_config_history(id_organizacion, created_at DESC);
