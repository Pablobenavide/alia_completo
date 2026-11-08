CREATE EXTENSION IF NOT EXISTS "pgcrypto";

CREATE TABLE organizacion (
    id_organizacion         UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    nombre_organizacion     TEXT NOT NULL,
    segmento_industria      TEXT,
    id_formulario           TEXT,
    estado_vinculo_formulario TEXT NOT NULL DEFAULT 'PENDIENTE'
        CHECK (estado_vinculo_formulario IN ('VINCULADO', 'PENDIENTE')),
    fecha_creacion          TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE usuario_sistema (
    id_user             UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    full_name           TEXT NOT NULL,
    email               TEXT NOT NULL UNIQUE,
    password_hash       TEXT NOT NULL,
    role                TEXT NOT NULL CHECK (role IN ('MAESTRO', 'SUPERVISOR', 'ANALISTA')),
    id_organizacion     UUID NOT NULL REFERENCES organizacion(id_organizacion) ON DELETE RESTRICT,
    supervisor_asignado UUID REFERENCES usuario_sistema(id_user) ON DELETE SET NULL,
    activo              BOOLEAN NOT NULL DEFAULT TRUE,
    creado_por          UUID REFERENCES usuario_sistema(id_user) ON DELETE SET NULL,
    fecha_creacion      TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX idx_usuario_sistema_organizacion ON usuario_sistema(id_organizacion);


CREATE TABLE dias_festivos (
    fecha           DATE PRIMARY KEY,
    descripcion     TEXT
);


CREATE TABLE pqr_request (
    id_pqr                  UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    id_organizacion         UUID NOT NULL REFERENCES organizacion(id_organizacion) ON DELETE RESTRICT,
    tracking_number         TEXT NOT NULL,
    ticket_type             TEXT NOT NULL CHECK (ticket_type IN ('PETITION', 'COMPLAINT', 'CLAIM', 'SUGGESTION')),
    priority                TEXT NOT NULL CHECK (priority IN ('URGENT', 'HIGH', 'MEDIUM', 'LOW')),
    department_code         TEXT,
    due_date                DATE,
    sanitized_text          TEXT,
    decision_justification  TEXT,
    created_at              TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at              TIMESTAMPTZ NOT NULL DEFAULT now(),
    CONSTRAINT uq_pqr_tracking_por_organizacion UNIQUE (id_organizacion, tracking_number)
);

CREATE INDEX idx_pqr_organizacion ON pqr_request(id_organizacion);

CREATE TABLE response_draft (
    id_response         UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    id_pqr              UUID NOT NULL UNIQUE REFERENCES pqr_request(id_pqr) ON DELETE RESTRICT,
    ia_draft_text       TEXT,
    final_approved_text TEXT,
    was_modified        BOOLEAN,
    estado              TEXT NOT NULL DEFAULT 'PENDIENTE' CHECK (estado IN ('PENDIENTE', 'APROBADO')),
    assigned_to         UUID REFERENCES usuario_sistema(id_user) ON DELETE SET NULL,
    reviewed_by_user    UUID REFERENCES usuario_sistema(id_user) ON DELETE SET NULL,
    created_at          TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at          TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX idx_response_draft_assigned_to ON response_draft(assigned_to);
CREATE INDEX idx_response_draft_estado ON response_draft(estado);


CREATE TABLE llm_usage_metrics (
    id_metric           UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    id_response         UUID NOT NULL UNIQUE REFERENCES response_draft(id_response) ON DELETE CASCADE,
    prompt_tokens       INT NOT NULL CHECK (prompt_tokens >= 0),
    completion_tokens   INT NOT NULL CHECK (completion_tokens >= 0),
    latency_ms          INT NOT NULL CHECK (latency_ms >= 0),
    ai_model_version    TEXT
);

CREATE TABLE sla_config (
    id_config           UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    id_organizacion     UUID NOT NULL REFERENCES organizacion(id_organizacion) ON DELETE RESTRICT,
    ticket_type         TEXT NOT NULL CHECK (ticket_type IN ('PETITION', 'COMPLAINT', 'CLAIM', 'SUGGESTION')),
    dias_limite         INT NOT NULL CHECK (dias_limite > 0),
    actualizado_por     UUID NOT NULL REFERENCES usuario_sistema(id_user) ON DELETE RESTRICT,
    updated_at          TIMESTAMPTZ NOT NULL DEFAULT now(),
    CONSTRAINT uq_sla_por_tipo_y_organizacion UNIQUE (id_organizacion, ticket_type)
);

CREATE TABLE documento_base_conocimiento (
    id_document         UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    id_organizacion     UUID NOT NULL REFERENCES organizacion(id_organizacion) ON DELETE RESTRICT,
    nombre_archivo      TEXT NOT NULL,
    tipo_documento      TEXT NOT NULL CHECK (tipo_documento IN ('NORMATIVA_INTERNA', 'NORMATIVA_LEGAL_EXTERNA')),
    department_code     TEXT,
    cargado_por         UUID NOT NULL REFERENCES usuario_sistema(id_user) ON DELETE RESTRICT,
    activo              BOOLEAN NOT NULL DEFAULT TRUE,
    uploaded_at         TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX idx_documento_organizacion ON documento_base_conocimiento(id_organizacion);

CREATE TABLE audit_log (
    id_log              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    id_pqr              UUID NOT NULL REFERENCES pqr_request(id_pqr) ON DELETE RESTRICT,
    id_response         UUID REFERENCES response_draft(id_response) ON DELETE SET NULL,
    action              TEXT NOT NULL CHECK (action IN (
                            'RECEIVED', 'RAG_SEARCH', 'LLM_GENERATED', 'DRAFT_SAVED',
                            'ASSIGNED', 'APPROVED', 'USER_CREATED', 'USER_DISABLED',
                            'USER_ROLE_CHANGED', 'PASSWORD_RESET', 'ALERT_SENT',
                            'DEADLINE_ESCALATED', 'PII_FILTERED', 'SENSITIVE_DATA_BLOCKED', 'PII_BLOCKED', 'LLM_RETRY', 'LLM_FAILED'
                        )),
    performed_by        TEXT NOT NULL,
    timestamp_event     TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX idx_audit_log_pqr ON audit_log(id_pqr);
CREATE INDEX idx_audit_log_response ON audit_log(id_response);

INSERT INTO dias_festivos (fecha, descripcion) VALUES
    ('2026-01-01', 'Año Nuevo'),
    ('2026-01-12', 'Día de los Reyes Magos'),
    ('2026-03-23', 'Día de San José'),
    ('2026-04-02', 'Jueves Santo'),
    ('2026-04-03', 'Viernes Santo'),
    ('2026-05-01', 'Día del Trabajo'),
    ('2026-05-18', 'Ascensión del Señor'),
    ('2026-06-08', 'Corpus Christi'),
    ('2026-06-15', 'Sagrado Corazón de Jesús'),
    ('2026-06-29', 'San Pedro y San Pablo'),
    ('2026-07-20', 'Día de la Independencia'),
    ('2026-08-07', 'Batalla de Boyacá'),
    ('2026-08-17', 'Asunción de la Virgen'),
    ('2026-10-12', 'Día de la Raza'),
    ('2026-11-02', 'Todos los Santos'),
    ('2026-11-16', 'Independencia de Cartagena'),
    ('2026-12-08', 'Inmaculada Concepción'),
    ('2026-12-25', 'Navidad');
