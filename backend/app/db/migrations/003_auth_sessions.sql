ALTER TABLE usuario_sistema
    ADD CONSTRAINT uq_usuario_id_y_organizacion
    UNIQUE (id_user, id_organizacion);

ALTER TABLE usuario_sistema
    ADD CONSTRAINT chk_usuario_supervisor_es_analista
    CHECK (supervisor_asignado IS NULL OR role = 'ANALISTA');

ALTER TABLE usuario_sistema
    ADD CONSTRAINT fk_analista_supervisor_misma_organizacion
    FOREIGN KEY (supervisor_asignado, id_organizacion)
    REFERENCES usuario_sistema (id_user, id_organizacion)
    ON DELETE SET NULL (supervisor_asignado);

CREATE TABLE supervisor_assignment_history (
    id_historial             UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    id_analista              UUID NOT NULL
        REFERENCES usuario_sistema(id_user) ON DELETE RESTRICT,
    id_supervisor_anterior   UUID
        REFERENCES usuario_sistema(id_user) ON DELETE SET NULL,
    id_supervisor_nuevo      UUID
        REFERENCES usuario_sistema(id_user) ON DELETE SET NULL,
    cambiado_por             UUID NOT NULL
        REFERENCES usuario_sistema(id_user) ON DELETE RESTRICT,
    fecha_cambio             TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX idx_supervisor_history_analista_fecha
    ON supervisor_assignment_history (id_analista, fecha_cambio DESC);

CREATE FUNCTION validar_supervisor_asignado()
RETURNS TRIGGER
LANGUAGE plpgsql
AS $$
DECLARE
    v_supervisor_role TEXT;
    v_supervisor_activo BOOLEAN;
BEGIN
    IF NEW.supervisor_asignado IS NOT NULL THEN
        IF NEW.role <> 'ANALISTA' THEN
            RAISE EXCEPTION 'Solo los analistas pueden tener un supervisor asignado';
        END IF;

        SELECT role, activo
        INTO v_supervisor_role, v_supervisor_activo
        FROM usuario_sistema
        WHERE id_user = NEW.supervisor_asignado
        FOR UPDATE;

        IF NOT FOUND
           OR v_supervisor_role <> 'SUPERVISOR'
           OR v_supervisor_activo <> TRUE THEN
            RAISE EXCEPTION 'El usuario asignado debe ser un supervisor activo';
        END IF;
    END IF;

    IF TG_OP = 'UPDATE'
       AND OLD.role = 'SUPERVISOR'
       AND NEW.role <> 'SUPERVISOR'
       AND EXISTS (
           SELECT 1
           FROM usuario_sistema
           WHERE supervisor_asignado = OLD.id_user
       ) THEN
        RAISE EXCEPTION 'No se puede cambiar el rol de un supervisor con analistas asignados';
    END IF;

    IF TG_OP = 'UPDATE'
       AND OLD.activo = TRUE
       AND NEW.activo = FALSE
       AND OLD.role = 'SUPERVISOR'
       AND EXISTS (
           SELECT 1
           FROM usuario_sistema
           WHERE supervisor_asignado = OLD.id_user
       ) THEN
        RAISE EXCEPTION 'No se puede desactivar un supervisor con analistas asignados';
    END IF;

    RETURN NEW;
END;
$$;

CREATE TRIGGER trg_validar_supervisor_asignado_insert
    BEFORE INSERT
    ON usuario_sistema
    FOR EACH ROW
    EXECUTE FUNCTION validar_supervisor_asignado();

CREATE TRIGGER trg_validar_supervisor_asignado_update
    BEFORE UPDATE OF role, id_organizacion, supervisor_asignado, activo
    ON usuario_sistema
    FOR EACH ROW
    EXECUTE FUNCTION validar_supervisor_asignado();
