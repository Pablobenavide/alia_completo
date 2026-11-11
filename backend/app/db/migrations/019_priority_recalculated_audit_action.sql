-- Permite registrar en audit_log los cambios de prioridad realizados por el scheduler SLA.
ALTER TABLE audit_log
    DROP CONSTRAINT IF EXISTS audit_log_action_check;

ALTER TABLE audit_log
    ADD CONSTRAINT audit_log_action_check CHECK (action IN (
        'RECEIVED', 'RAG_SEARCH', 'LLM_GENERATED', 'DRAFT_SAVED',
        'ASSIGNED', 'APPROVED', 'RESPONSE_SENT', 'CLOSED', 'DRAFT_EDITED', 'USER_CREATED', 'USER_DISABLED',
        'USER_ROLE_CHANGED', 'PASSWORD_RESET', 'ALERT_SENT', 'EMAIL_SENT', 'EMAIL_FAILED',
        'DEADLINE_ESCALATED',
        'PII_FILTERED', 'SENSITIVE_DATA_BLOCKED', 'PII_BLOCKED',
        'LLM_RETRY', 'LLM_FAILED', 'PRIORITY_RECALCULATED'
    ));
