CREATE TABLE IF NOT EXISTS plantillas_respuesta (
    id SERIAL PRIMARY KEY,
    id_organizacion UUID NOT NULL REFERENCES organizacion(id_organizacion) ON DELETE CASCADE,
    nombre VARCHAR(255) NOT NULL,
    tipo_resolucion VARCHAR(50) NOT NULL CHECK (tipo_resolucion IN ('procedente', 'no_procedente', 'parcial')),
    contenido TEXT NOT NULL,
    activa BOOLEAN NOT NULL DEFAULT TRUE,
    fecha_creacion TIMESTAMPTZ NOT NULL DEFAULT now(),
    fecha_actualizacion TIMESTAMPTZ
);

CREATE INDEX IF NOT EXISTS ix_plantilla_org_tipo ON plantillas_respuesta (id_organizacion, tipo_resolucion);
