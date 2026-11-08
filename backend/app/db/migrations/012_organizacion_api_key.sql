-- Migración 012: Soporte para clave de acceso / API Key por organización (HU-20)
-- Permite que los sistemas de triaje externos se autentiquen directamente
-- mediante una credencial propia de la organización sin requerir sesión de usuario.

ALTER TABLE organizacion
    ADD COLUMN IF NOT EXISTS api_key TEXT UNIQUE;

CREATE INDEX IF NOT EXISTS idx_organizacion_api_key ON organizacion(api_key);

-- Asignar claves seguras para organizaciones existentes que no tengan una
UPDATE organizacion
SET api_key = 'org_key_' || substr(md5(id_organizacion::text || now()::text), 1, 24)
WHERE api_key IS NULL;

COMMENT ON COLUMN organizacion.api_key IS 'Clave de acceso API propia de la organización para sistemas externos de triaje (HU-20)';
