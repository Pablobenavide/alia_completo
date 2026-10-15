CREATE SCHEMA IF NOT EXISTS external_system;

CREATE TABLE IF NOT EXISTS external_system.customer_profile (
    id_organizacion UUID NOT NULL,
    customer_reference TEXT NOT NULL,
    display_name TEXT,
    email TEXT,
    phone TEXT,
    PRIMARY KEY (id_organizacion, customer_reference)
);

CREATE TABLE IF NOT EXISTS external_system.account (
    id_organizacion UUID NOT NULL,
    account_reference TEXT NOT NULL,
    customer_reference TEXT NOT NULL,
    account_type TEXT NOT NULL,
    status TEXT NOT NULL,
    balance NUMERIC(14, 2),
    currency CHAR(3),
    opened_at DATE,
    PRIMARY KEY (id_organizacion, account_reference),
    FOREIGN KEY (id_organizacion, customer_reference)
        REFERENCES external_system.customer_profile (id_organizacion, customer_reference)
        ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS external_system.purchase (
    id_organizacion UUID NOT NULL,
    purchase_reference TEXT NOT NULL,
    customer_reference TEXT NOT NULL,
    account_reference TEXT,
    product_name TEXT NOT NULL,
    status TEXT NOT NULL,
    purchase_date DATE,
    amount NUMERIC(14, 2),
    currency CHAR(3),
    delivery_status TEXT,
    PRIMARY KEY (id_organizacion, purchase_reference),
    FOREIGN KEY (id_organizacion, customer_reference)
        REFERENCES external_system.customer_profile (id_organizacion, customer_reference)
        ON DELETE CASCADE,
    FOREIGN KEY (id_organizacion, account_reference)
        REFERENCES external_system.account (id_organizacion, account_reference)
        ON DELETE SET NULL (account_reference)
);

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

CREATE INDEX IF NOT EXISTS ix_external_case_tracking
    ON external_system.service_case (id_organizacion, tracking_number);

CREATE INDEX IF NOT EXISTS ix_external_account_customer_date
    ON external_system.account (id_organizacion, customer_reference, opened_at DESC);

CREATE INDEX IF NOT EXISTS ix_external_purchase_customer_date
    ON external_system.purchase (id_organizacion, customer_reference, purchase_date DESC);
