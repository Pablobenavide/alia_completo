-- Migración 021: Alinear columnas faltantes en external_system (compatible con RAGContextRetriever)

ALTER TABLE external_system.customer_profile
    ADD COLUMN IF NOT EXISTS cedula TEXT,
    ADD COLUMN IF NOT EXISTS address TEXT,
    ADD COLUMN IF NOT EXISTS city TEXT,
    ADD COLUMN IF NOT EXISTS created_at TIMESTAMPTZ NOT NULL DEFAULT now();

ALTER TABLE external_system.purchase
    ADD COLUMN IF NOT EXISTS invoice_number TEXT,
    ADD COLUMN IF NOT EXISTS payment_method TEXT,
    ADD COLUMN IF NOT EXISTS payment_details TEXT,
    ADD COLUMN IF NOT EXISTS delivery_address TEXT,
    ADD COLUMN IF NOT EXISTS channel TEXT,
    ADD COLUMN IF NOT EXISTS created_at TIMESTAMPTZ NOT NULL DEFAULT now();

CREATE INDEX IF NOT EXISTS ix_external_customer_cedula
    ON external_system.customer_profile (id_organizacion, cedula);

CREATE INDEX IF NOT EXISTS ix_external_customer_email
    ON external_system.customer_profile (id_organizacion, email);

CREATE INDEX IF NOT EXISTS ix_external_customer_phone
    ON external_system.customer_profile (id_organizacion, phone);

CREATE INDEX IF NOT EXISTS ix_external_purchase_invoice
    ON external_system.purchase (id_organizacion, invoice_number);
