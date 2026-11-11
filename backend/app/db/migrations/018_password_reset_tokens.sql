CREATE TABLE IF NOT EXISTS password_reset_token (
    id_token         UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    id_usuario       UUID NOT NULL REFERENCES usuario_sistema(id_user) ON DELETE CASCADE,
    email            TEXT NOT NULL,
    token_hash       TEXT NOT NULL,
    token_plano      TEXT,
    expira_en        TIMESTAMPTZ NOT NULL,
    utilizado        BOOLEAN NOT NULL DEFAULT FALSE,
    fecha_creacion   TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS idx_password_reset_token_email_expira
    ON password_reset_token (email, utilizado, expira_en);

CREATE INDEX IF NOT EXISTS idx_password_reset_token_usuario
    ON password_reset_token (id_usuario, fecha_creacion DESC);
