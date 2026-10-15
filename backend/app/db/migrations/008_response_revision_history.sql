ALTER TABLE response_draft
    ADD COLUMN IF NOT EXISTS edited_text TEXT;

ALTER TABLE audit_log
    DROP CONSTRAINT IF EXISTS audit_log_action_check;

ALTER TABLE audit_log
    ADD CONSTRAINT audit_log_action_check CHECK (action IN (
        'RECEIVED', 'RAG_SEARCH', 'LLM_GENERATED', 'DRAFT_SAVED',
        'ASSIGNED', 'APPROVED', 'DRAFT_EDITED', 'USER_CREATED', 'USER_DISABLED',
        'USER_ROLE_CHANGED', 'PASSWORD_RESET', 'ALERT_SENT',
        'DEADLINE_ESCALATED'
    ));

CREATE TABLE IF NOT EXISTS response_revision (
    id_revision UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    id_response UUID NOT NULL
        REFERENCES response_draft(id_response) ON DELETE RESTRICT,
    id_pqr UUID NOT NULL
        REFERENCES pqr_request(id_pqr) ON DELETE RESTRICT,
    edited_by UUID NOT NULL
        REFERENCES usuario_sistema(id_user) ON DELETE RESTRICT,
    revision_type TEXT NOT NULL
        CHECK (revision_type IN ('EDIT', 'APPROVED')),
    response_text TEXT NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS ix_response_revision_response_date
    ON response_revision (id_response, created_at DESC);

CREATE INDEX IF NOT EXISTS ix_response_revision_pqr_date
    ON response_revision (id_pqr, created_at DESC);
