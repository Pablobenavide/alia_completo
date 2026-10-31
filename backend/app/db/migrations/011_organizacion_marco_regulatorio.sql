-- Migración 011: Soporte para Marco Regulatorio y Entidades de Vigilancia en Organización
ALTER TABLE organizacion
    ADD COLUMN IF NOT EXISTS entidades_regulatorias JSONB DEFAULT '[]'::jsonb,
    ADD COLUMN IF NOT EXISTS entidad_regulatoria TEXT;

COMMENT ON COLUMN organizacion.entidades_regulatorias IS 'Lista de entidades de vigilancia del marco regulatorio (ej. SIC, SFC, Supersalud)';
COMMENT ON COLUMN organizacion.entidad_regulatoria IS 'Entidad regulatoria principal asignada a la organización';
