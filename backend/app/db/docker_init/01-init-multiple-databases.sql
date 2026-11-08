-- Script ejecutado automáticamente al iniciar el contenedor PostgreSQL por primera vez
-- Crea la base de datos independiente para los datos simulados de la empresa

SELECT 'CREATE DATABASE pqr_empresa_externa'
WHERE NOT EXISTS (SELECT FROM pg_database WHERE datname = 'pqr_empresa_externa')\gexec
