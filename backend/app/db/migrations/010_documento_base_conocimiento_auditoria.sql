-- HU-17: Carga y administración de la base de conocimiento institucional y legal
-- Permite registrar quién desactivó cada documento y almacenar atributos adicionales para auditoría

ALTER TABLE documento_base_conocimiento
    ADD COLUMN IF NOT EXISTS desactivado_por UUID REFERENCES usuario_sistema(id_user) ON DELETE SET NULL,
    ADD COLUMN IF NOT EXISTS fecha_desactivacion TIMESTAMPTZ,
    ADD COLUMN IF NOT EXISTS hash_contenido TEXT,
    ADD COLUMN IF NOT EXISTS chunks_generados INT DEFAULT 0,
    ADD COLUMN IF NOT EXISTS formato TEXT,
    ADD COLUMN IF NOT EXISTS descripcion TEXT,
    ADD COLUMN IF NOT EXISTS ticket_type TEXT DEFAULT 'todas';

CREATE INDEX IF NOT EXISTS idx_documento_activo ON documento_base_conocimiento(id_organizacion, activo);
CREATE INDEX IF NOT EXISTS idx_documento_tipo ON documento_base_conocimiento(id_organizacion, tipo_documento);
