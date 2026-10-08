CREATE TABLE auth_session (
    id_session      UUID PRIMARY KEY,
    id_user         UUID NOT NULL REFERENCES usuario_sistema(id_user) ON DELETE CASCADE,
    refresh_jti     UUID NOT NULL,
    expires_at      TIMESTAMPTZ NOT NULL,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT now(),
    revoked_at      TIMESTAMPTZ
);

CREATE INDEX idx_auth_session_user ON auth_session(id_user);
CREATE INDEX idx_auth_session_expiration ON auth_session(expires_at);

CREATE TABLE auth_history (
    id_event        UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    id_user         UUID REFERENCES usuario_sistema(id_user) ON DELETE SET NULL,
    id_organizacion UUID NOT NULL REFERENCES organizacion(id_organizacion) ON DELETE RESTRICT,
    action          TEXT NOT NULL CHECK (action IN ('LOGIN', 'LOGOUT')),
    id_session      UUID NOT NULL,
    occurred_at     TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX idx_auth_history_org_date
    ON auth_history(id_organizacion, occurred_at DESC);
CREATE INDEX idx_auth_history_user_date
    ON auth_history(id_user, occurred_at DESC);
