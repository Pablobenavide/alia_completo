-- Migración 017: Envío automático de respuestas por correo y switch en organización
ALTER TABLE organizacion
    ADD COLUMN IF NOT EXISTS envio_automatico_email BOOLEAN NOT NULL DEFAULT TRUE;

ALTER TABLE pqr_request
    ADD COLUMN IF NOT EXISTS client_email TEXT;

ALTER TABLE pqr_request
    ADD COLUMN IF NOT EXISTS client_name TEXT;

-- Actualizar restricción CHECK de audit_log para permitir registrar eventos de envío de correo
ALTER TABLE audit_log
    DROP CONSTRAINT IF EXISTS audit_log_action_check;

ALTER TABLE audit_log
    ADD CONSTRAINT audit_log_action_check CHECK (action IN (
        'RECEIVED', 'RAG_SEARCH', 'LLM_GENERATED', 'DRAFT_SAVED',
        'ASSIGNED', 'APPROVED', 'RESPONSE_SENT', 'CLOSED', 'DRAFT_EDITED', 'USER_CREATED', 'USER_DISABLED',
        'USER_ROLE_CHANGED', 'PASSWORD_RESET', 'ALERT_SENT', 'EMAIL_SENT', 'EMAIL_FAILED',
        'DEADLINE_ESCALATED',
        'PII_FILTERED', 'SENSITIVE_DATA_BLOCKED', 'PII_BLOCKED',
        'LLM_RETRY', 'LLM_FAILED'
    ));

COMMENT ON COLUMN organizacion.envio_automatico_email IS 'Habilita o deshabilita el envío automático por correo al remitente cuando se aprueba la respuesta';
COMMENT ON COLUMN pqr_request.client_email IS 'Correo electrónico registrado del usuario solicitante';
COMMENT ON COLUMN pqr_request.client_name IS 'Nombre del solicitante registrado';
