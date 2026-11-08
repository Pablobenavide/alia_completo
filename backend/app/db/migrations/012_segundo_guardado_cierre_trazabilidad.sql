-- Migración 012: HU-26 Segundo guardado y cierre de trazabilidad
-- Amplía la restricción CHECK de audit_log para soportar explícitamente el evento de envío 'RESPONSE_SENT' y cierre 'CLOSED'

ALTER TABLE audit_log
    DROP CONSTRAINT IF EXISTS audit_log_action_check;

ALTER TABLE audit_log
    ADD CONSTRAINT audit_log_action_check CHECK (action IN (
        'RECEIVED', 'RAG_SEARCH', 'LLM_GENERATED', 'DRAFT_SAVED',
        'ASSIGNED', 'APPROVED', 'RESPONSE_SENT', 'CLOSED', 'DRAFT_EDITED', 'USER_CREATED', 'USER_DISABLED',
        'USER_ROLE_CHANGED', 'PASSWORD_RESET', 'ALERT_SENT',
        'DEADLINE_ESCALATED',
        'PII_FILTERED', 'SENSITIVE_DATA_BLOCKED', 'PII_BLOCKED',
        'LLM_RETRY', 'LLM_FAILED'
    ));

ALTER TABLE response_revision
    DROP CONSTRAINT IF EXISTS response_revision_revision_type_check;

ALTER TABLE response_revision
    ADD CONSTRAINT response_revision_revision_type_check CHECK (revision_type IN (
        'EDIT', 'APPROVED', 'RESPONSE_SENT', 'CLOSED'
    ));

COMMENT ON COLUMN response_draft.final_approved_text IS 'HU-26: Segundo guardado con texto final aprobado/enviado para comparación y cierre legal';
COMMENT ON COLUMN response_draft.was_modified IS 'HU-26: Indicador booleano de si el texto final difiere del borrador original de IA';
