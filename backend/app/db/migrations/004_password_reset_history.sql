CREATE TABLE IF NOT EXISTS password_reset_history (
    id_historial     UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    id_usuario       UUID NOT NULL REFERENCES usuario_sistema(id_user) ON DELETE CASCADE,
    restablecido_por UUID NOT NULL REFERENCES usuario_sistema(id_user) ON DELETE RESTRICT,
    fecha_cambio     TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS idx_password_reset_usuario_fecha
    ON password_reset_history (id_usuario, fecha_cambio DESC);
