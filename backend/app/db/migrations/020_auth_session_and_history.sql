-- Migración 020: Crear tablas auth_session y auth_history requeridas por /api/v1/auth/*

CREATE TABLE IF NOT EXISTS auth_session (
    id_session UUID PRIMARY KEY,
    id_user UUID NOT NULL REFERENCES usuario_sistema(id_user) ON DELETE CASCADE,
    refresh_jti TEXT NOT NULL,
    expires_at TIMESTAMPTZ NOT NULL,
    revoked_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS ix_auth_session_user ON auth_session (id_user);
CREATE INDEX IF NOT EXISTS ix_auth_session_refresh_jti ON auth_session (refresh_jti);

CREATE TABLE IF NOT EXISTS auth_history (
    id_history UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    id_user UUID NOT NULL REFERENCES usuario_sistema(id_user) ON DELETE CASCADE,
    id_organizacion UUID NOT NULL REFERENCES organizacion(id_organizacion) ON DELETE CASCADE,
    action TEXT NOT NULL,
    id_session UUID,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS ix_auth_history_org_created ON auth_history (id_organizacion, created_at DESC);
CREATE INDEX IF NOT EXISTS ix_auth_history_user ON auth_history (id_user);
