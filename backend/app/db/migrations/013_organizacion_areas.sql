-- Migración 013: Tabla para gestión de áreas/departamentos de la organización

CREATE TABLE IF NOT EXISTS organizacion_area (
    id_area         UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    id_organizacion UUID NOT NULL REFERENCES organizacion(id_organizacion) ON DELETE CASCADE,
    codigo          TEXT NOT NULL,
    nombre          TEXT NOT NULL,
    descripcion     TEXT,
    activo          BOOLEAN NOT NULL DEFAULT TRUE,
    fecha_creacion  TIMESTAMPTZ NOT NULL DEFAULT now(),
    CONSTRAINT uq_organizacion_area_codigo UNIQUE (id_organizacion, codigo)
);

CREATE INDEX IF NOT EXISTS idx_organizacion_area_org ON organizacion_area(id_organizacion);
