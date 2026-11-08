-- Esquema de base de datos para simular información empresarial externa (CRM, ERP, Facturación)
-- Base de datos: pqr_empresa_externa

CREATE SCHEMA IF NOT EXISTS external_system;

-- 1. Perfiles de Clientes (Información personal, cédula y de contacto)
CREATE TABLE IF NOT EXISTS external_system.customer_profile (
    id_organizacion UUID NOT NULL,
    customer_reference TEXT NOT NULL,
    cedula TEXT,
    display_name TEXT NOT NULL,
    email TEXT NOT NULL,
    phone TEXT NOT NULL,
    address TEXT,
    city TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    PRIMARY KEY (id_organizacion, customer_reference)
);

-- 2. Cuentas del Cliente (Productos financieros o cuentas internas del cliente)
CREATE TABLE IF NOT EXISTS external_system.account (
    id_organizacion UUID NOT NULL,
    account_reference TEXT NOT NULL,
    customer_reference TEXT NOT NULL,
    account_type TEXT NOT NULL,
    status TEXT NOT NULL,
    balance NUMERIC(14, 2),
    currency CHAR(3) NOT NULL DEFAULT 'COP',
    opened_at DATE NOT NULL,
    PRIMARY KEY (id_organizacion, account_reference),
    FOREIGN KEY (id_organizacion, customer_reference)
        REFERENCES external_system.customer_profile (id_organizacion, customer_reference)
        ON DELETE CASCADE
);

-- 3. Información de Compras y Facturación (Facturas, valores, fechas, medios de pago)
CREATE TABLE IF NOT EXISTS external_system.purchase (
    id_organizacion UUID NOT NULL,
    purchase_reference TEXT NOT NULL,
    invoice_number TEXT NOT NULL,
    customer_reference TEXT NOT NULL,
    account_reference TEXT,
    product_name TEXT NOT NULL,
    status TEXT NOT NULL,
    purchase_date DATE NOT NULL,
    amount NUMERIC(14, 2) NOT NULL,
    currency CHAR(3) NOT NULL DEFAULT 'COP',
    payment_method TEXT NOT NULL,
    payment_details TEXT,
    delivery_status TEXT,
    delivery_address TEXT,
    channel TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    PRIMARY KEY (id_organizacion, purchase_reference),
    FOREIGN KEY (id_organizacion, customer_reference)
        REFERENCES external_system.customer_profile (id_organizacion, customer_reference)
        ON DELETE CASCADE,
    FOREIGN KEY (id_organizacion, account_reference)
        REFERENCES external_system.account (id_organizacion, account_reference)
        ON DELETE SET NULL
);

-- 4. Casos Operativos / CRM (Historial de soporte y radicados)
CREATE TABLE IF NOT EXISTS external_system.service_case (
    id_organizacion UUID NOT NULL,
    external_case_reference TEXT NOT NULL,
    tracking_number TEXT NOT NULL,
    customer_reference TEXT NOT NULL,
    summary TEXT NOT NULL,
    status TEXT NOT NULL,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    PRIMARY KEY (id_organizacion, external_case_reference),
    FOREIGN KEY (id_organizacion, customer_reference)
        REFERENCES external_system.customer_profile (id_organizacion, customer_reference)
        ON DELETE CASCADE
);

-- Índices de consulta de alto rendimiento
CREATE INDEX IF NOT EXISTS ix_external_customer_cedula
    ON external_system.customer_profile (id_organizacion, cedula);

CREATE INDEX IF NOT EXISTS ix_external_customer_email
    ON external_system.customer_profile (id_organizacion, email);

CREATE INDEX IF NOT EXISTS ix_external_customer_phone
    ON external_system.customer_profile (id_organizacion, phone);

CREATE INDEX IF NOT EXISTS ix_external_account_customer_date
    ON external_system.account (id_organizacion, customer_reference, opened_at DESC);

CREATE INDEX IF NOT EXISTS ix_external_purchase_customer_date
    ON external_system.purchase (id_organizacion, customer_reference, purchase_date DESC);

CREATE INDEX IF NOT EXISTS ix_external_purchase_invoice
    ON external_system.purchase (id_organizacion, invoice_number);

CREATE INDEX IF NOT EXISTS ix_external_case_tracking
    ON external_system.service_case (id_organizacion, tracking_number);
