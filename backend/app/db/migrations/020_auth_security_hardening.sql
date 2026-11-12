-- Migración 020: Tablas de sesiones, auditoría de autenticación, rate limiting y blacklist de access tokens

CREATE TABLE IF NOT EXISTS auth_session (
    id_session      UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    id_user         UUID NOT NULL REFERENCES usuario_sistema(id_user) ON DELETE CASCADE,
    refresh_jti     TEXT NOT NULL,
    expires_at      TIMESTAMPTZ NOT NULL,
    revoked_at      TIMESTAMPTZ,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS idx_auth_session_user ON auth_session (id_user, revoked_at, expires_at);

CREATE TABLE IF NOT EXISTS auth_history (
    id_history      UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    id_user         UUID NOT NULL REFERENCES usuario_sistema(id_user) ON DELETE CASCADE,
    id_organizacion UUID NOT NULL REFERENCES organizacion(id_organizacion) ON DELETE CASCADE,
    action          TEXT NOT NULL,
    id_session      UUID,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS idx_auth_history_user ON auth_history (id_user, created_at DESC);

CREATE TABLE IF NOT EXISTS login_attempts (
    id              BIGSERIAL PRIMARY KEY,
    identifier      TEXT NOT NULL,
    ip_address      TEXT,
    attempted_at    TIMESTAMPTZ NOT NULL DEFAULT now(),
    success         BOOLEAN NOT NULL DEFAULT FALSE
);

CREATE INDEX IF NOT EXISTS idx_login_attempts_identifier_time
    ON login_attempts (identifier, attempted_at DESC);

CREATE TABLE IF NOT EXISTS revoked_access_tokens (
    jti             TEXT PRIMARY KEY,
    expires_at      TIMESTAMPTZ,
    revoked_at      TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS idx_revoked_access_tokens_expires
    ON revoked_access_tokens (expires_at);

