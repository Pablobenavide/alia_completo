-- Script ejecutado automáticamente al iniciar el contenedor PostgreSQL por primera vez
-- Crea las bases de datos independientes para ALIA (datos externos simulados) y PQRS

SELECT 'CREATE DATABASE pqr_empresa_externa'
WHERE NOT EXISTS (SELECT FROM pg_database WHERE datname = 'pqr_empresa_externa')\gexec

SELECT 'CREATE DATABASE pqrs_db'
WHERE NOT EXISTS (SELECT FROM pg_database WHERE datname = 'pqrs_db')\gexec

SELECT 'CREATE DATABASE pqrs_db_test'
WHERE NOT EXISTS (SELECT FROM pg_database WHERE datname = 'pqrs_db_test')\gexec
