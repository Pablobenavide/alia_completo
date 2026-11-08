-- Migración 015: Marca para saber si la organización ya fue inicializada con áreas por defecto
ALTER TABLE organizacion ADD COLUMN IF NOT EXISTS areas_inicializadas BOOLEAN NOT NULL DEFAULT FALSE;

-- Marcar como inicializadas las organizaciones que ya tienen o tuvieron áreas
UPDATE organizacion
SET areas_inicializadas = TRUE
WHERE id_organizacion IN (SELECT DISTINCT id_organizacion FROM organizacion_area);
