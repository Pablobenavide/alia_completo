-- Migración 010: Ampliar restricción de prioridad para incluir 'URGENT' e indexar vencimiento (HU-14)

ALTER TABLE pqr_request DROP CONSTRAINT IF EXISTS pqr_request_priority_check;

ALTER TABLE pqr_request ADD CONSTRAINT pqr_request_priority_check
    CHECK (priority IN ('URGENT', 'HIGH', 'MEDIUM', 'LOW'));

CREATE INDEX IF NOT EXISTS idx_pqr_priority_due_date
    ON pqr_request(id_organizacion, priority, due_date);
