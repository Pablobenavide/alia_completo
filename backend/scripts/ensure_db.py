"""Asegura que la base de datos separada del módulo PQRS exista antes de migrar."""

import os
import re

import psycopg
from psycopg import sql


def ensure_database_exists() -> None:
    user = os.environ["POSTGRES_USER"]
    password = os.environ["POSTGRES_PASSWORD"]
    host = os.environ.get("POSTGRES_HOST", "postgres")
    port = os.environ.get("POSTGRES_PORT", "5432")
    admin_db = os.environ.get("POSTGRES_DB", "pqr_asistente")
    target_db = os.environ.get("PQRS_DB", "pqrs_db")

    if not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", target_db):
        raise ValueError(f"Nombre de base de datos inválido: {target_db!r}")

    conninfo = f"postgresql://{user}:{password}@{host}:{port}/{admin_db}"
    with psycopg.connect(conninfo, autocommit=True) as conn:
        exists = conn.execute(
            "SELECT 1 FROM pg_database WHERE datname = %s", (target_db,)
        ).fetchone()
        if not exists:
            conn.execute(
                sql.SQL("CREATE DATABASE {}").format(sql.Identifier(target_db))
            )
            print(f"[ensure_db] Base de datos '{target_db}' creada.")
        else:
            print(f"[ensure_db] Base de datos '{target_db}' ya existe.")


if __name__ == "__main__":
    ensure_database_exists()

