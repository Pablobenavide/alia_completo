-- HU-22: Garantizar que el borrador de la IA nunca se sobrescribe tras el primer guardado

CREATE OR REPLACE FUNCTION protect_ia_draft_immutability()
RETURNS TRIGGER AS $$
BEGIN
    IF OLD.ia_draft_text IS NOT NULL AND NEW.ia_draft_text IS DISTINCT FROM OLD.ia_draft_text THEN
        RAISE EXCEPTION 'El borrador de la IA nunca se sobrescribe tras el primer guardado';
    END IF;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

DROP TRIGGER IF EXISTS trg_protect_ia_draft_immutability ON response_draft;

CREATE TRIGGER trg_protect_ia_draft_immutability
BEFORE UPDATE OF ia_draft_text ON response_draft
FOR EACH ROW
EXECUTE FUNCTION protect_ia_draft_immutability();

-- Índice para optimizar consultas de verificación de borradores pendientes por PQR y organización
CREATE INDEX IF NOT EXISTS idx_response_draft_pqr_estado ON response_draft(id_pqr, estado);
