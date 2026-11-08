-- Migración 012: Acciones de auditoría para invocación de LLM, reintentos y trazabilidad (HU-21)
-- Amplía la restricción CHECK de audit_log para permitir registrar eventos de búsqueda RAG, invocación de LLM, reintentos y fallos.

ALTER TABLE audit_log
    DROP CONSTRAINT IF EXISTS audit_log_action_check;

ALTER TABLE audit_log
    ADD CONSTRAINT audit_log_action_check CHECK (action IN (
        'RECEIVED', 'RAG_SEARCH', 'LLM_GENERATED', 'DRAFT_SAVED',
        'ASSIGNED', 'APPROVED', 'DRAFT_EDITED', 'USER_CREATED', 'USER_DISABLED',
        'USER_ROLE_CHANGED', 'PASSWORD_RESET', 'ALERT_SENT',
        'DEADLINE_ESCALATED',
        'PII_FILTERED', 'SENSITIVE_DATA_BLOCKED', 'PII_BLOCKED',
        'LLM_RETRY', 'LLM_FAILED'
    ));
