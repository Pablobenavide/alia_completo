-- Migración 014: Registro de eventos externos procesados para control de idempotencia

CREATE TABLE IF NOT EXISTS processed_external_events (
    event_id UUID PRIMARY KEY,
    event_type TEXT NOT NULL,
    ticket_id UUID,
    tracking_number TEXT,
    id_organizacion UUID,
    status TEXT NOT NULL DEFAULT 'PROCESSED',
    processed_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    payload JSONB
);

CREATE INDEX IF NOT EXISTS idx_processed_events_tracking ON processed_external_events(tracking_number);
CREATE INDEX IF NOT EXISTS idx_processed_events_org ON processed_external_events(id_organizacion);
