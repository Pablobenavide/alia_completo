CREATE TABLE marco_normativo (
    id_marco_normativo   UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    nombre               TEXT NOT NULL UNIQUE,
    descripcion          TEXT,
    activo               BOOLEAN NOT NULL DEFAULT TRUE,
    fecha_creacion       TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE organizacion_marco_normativo (
    id_organizacion      UUID NOT NULL REFERENCES organizacion(id_organizacion) ON DELETE CASCADE,
    id_marco_normativo   UUID NOT NULL REFERENCES marco_normativo(id_marco_normativo) ON DELETE RESTRICT,
    fecha_asignacion     TIMESTAMPTZ NOT NULL DEFAULT now(),
    PRIMARY KEY (id_organizacion, id_marco_normativo)
);

CREATE INDEX idx_org_marco_normativo ON organizacion_marco_normativo(id_marco_normativo);

ALTER TABLE documento_base_conocimiento
    ALTER COLUMN id_organizacion DROP NOT NULL;

ALTER TABLE documento_base_conocimiento
    ADD COLUMN id_marco_normativo UUID REFERENCES marco_normativo(id_marco_normativo) ON DELETE RESTRICT;

ALTER TABLE documento_base_conocimiento
    ADD COLUMN fecha_vigencia_desde DATE,
    ADD COLUMN fecha_vigencia_hasta DATE;

ALTER TABLE documento_base_conocimiento
    ADD CONSTRAINT chk_documento_pertenece_a_uno CHECK (
        (id_organizacion IS NOT NULL AND id_marco_normativo IS NULL)
        OR
        (id_organizacion IS NULL AND id_marco_normativo IS NOT NULL)
    );

CREATE INDEX idx_documento_marco_normativo ON documento_base_conocimiento(id_marco_normativo);