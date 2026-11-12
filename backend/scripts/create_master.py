"""Bootstrap script to create the first unified MASTER/MAESTRO user.

Usage (interactive inside Docker):
    docker compose exec -it api-pqrs python scripts/create_master.py

Usage (non-interactive CLI args):
    docker compose exec api-pqrs python scripts/create_master.py \
        --username master --email master@alia.local --full-name "Admin Master"

The script creates the MASTER user in ``pqrs_db.funcionarios`` and synchronizes
the corresponding organization (``Organización Demo``), ``MAESTRO`` user, and
default ``sla_config`` rows into ALIA (``pqr_asistente``) without hardcoding
any credentials.
"""

import argparse
import getpass
import os
import sys
from pathlib import Path
from uuid import UUID

# Ensure ``app`` is importable from any working directory.
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from sqlalchemy import create_engine, select, text
from sqlalchemy.engine import make_url

# Import all models before importing a specific model so SQLAlchemy can resolve
# relationships such as Ticket -> AIAuditAttempt.
import app.modules.pqrs.models  # noqa: F401
import app.modules.pqrs.models.audit_attempt  # noqa: F401

from app.modules.pqrs.core.config import settings
from app.modules.pqrs.core.database import SessionLocal
from app.modules.pqrs.core.security import hash_password
from app.modules.pqrs.models.funcionario import Funcionario, FuncionarioRole

DEFAULT_ORGANIZATION_ID = "550e8400-e29b-41d4-a716-446655440000"
DEFAULT_ORGANIZATION_NAME = "Organización Demo"
DEFAULT_SLA_DAYS: tuple[tuple[str, int], ...] = (
    ("PETITION", 15),
    ("COMPLAINT", 15),
    ("CLAIM", 15),
    ("SUGGESTION", 15),
)


def _build_alia_database_url() -> str:
    target_db = os.environ.get("POSTGRES_DB") or settings.POSTGRES_DB or "pqr_asistente"
    user = os.environ.get("POSTGRES_USER") or settings.POSTGRES_USER
    password = os.environ.get("POSTGRES_PASSWORD") or settings.POSTGRES_PASSWORD
    host = os.environ.get("POSTGRES_HOST") or settings.POSTGRES_HOST or "postgres"
    port = os.environ.get("POSTGRES_PORT") or str(settings.POSTGRES_PORT or 5432)

    if user and password:
        return f"postgresql+psycopg://{user}:{password}@{host}:{port}/{target_db}"

    url = make_url(settings.DATABASE_URL)
    return str(url.set(database=target_db))


def _sync_master_to_alia(
    *,
    master_id: UUID,
    email: str,
    full_name: str,
    password_hash: str,
    organization_id: UUID,
    organization_name: str,
) -> bool:
    alia_url = _build_alia_database_url()
    raw_api_key = (
        os.environ.get("COMPANERO_API_KEY") or settings.COMPANERO_API_KEY or ""
    ).strip() or None

    engine = create_engine(alia_url, pool_pre_ping=True)
    try:
        with engine.begin() as conn:
            conn.execute(
                text(
                    """
                    INSERT INTO organizacion (id_organizacion, nombre_organizacion, api_key)
                    VALUES (:id_org, :nombre_org, :api_key)
                    ON CONFLICT (id_organizacion) DO UPDATE
                    SET nombre_organizacion = COALESCE(organizacion.nombre_organizacion, EXCLUDED.nombre_organizacion),
                        api_key = COALESCE(EXCLUDED.api_key, organizacion.api_key)
                    """
                ),
                {
                    "id_org": organization_id,
                    "nombre_org": organization_name,
                    "api_key": raw_api_key,
                },
            )

            existing_user_id = conn.execute(
                text(
                    """
                    SELECT id_user
                    FROM usuario_sistema
                    WHERE id_user = :id_user
                       OR lower(email) = lower(:email)
                    LIMIT 1
                    """
                ),
                {"id_user": master_id, "email": email},
            ).scalar()

            if existing_user_id is not None:
                alia_user_id = existing_user_id
                conn.execute(
                    text(
                        """
                        UPDATE usuario_sistema
                        SET full_name = :full_name,
                            email = :email,
                            password_hash = :password_hash,
                            role = 'MAESTRO',
                            id_organizacion = :id_org,
                            activo = TRUE
                        WHERE id_user = :id_user
                        """
                    ),
                    {
                        "id_user": alia_user_id,
                        "full_name": full_name,
                        "email": email,
                        "password_hash": password_hash,
                        "id_org": organization_id,
                    },
                )
            else:
                alia_user_id = master_id
                conn.execute(
                    text(
                        """
                        INSERT INTO usuario_sistema (
                            id_user, full_name, email, password_hash,
                            role, id_organizacion, activo
                        )
                        VALUES (
                            :id_user, :full_name, :email, :password_hash,
                            'MAESTRO', :id_org, TRUE
                        )
                        """
                    ),
                    {
                        "id_user": alia_user_id,
                        "full_name": full_name,
                        "email": email,
                        "password_hash": password_hash,
                        "id_org": organization_id,
                    },
                )

            for ticket_type, dias_limite in DEFAULT_SLA_DAYS:
                conn.execute(
                    text(
                        """
                        INSERT INTO sla_config (
                            id_organizacion, ticket_type, dias_limite, actualizado_por
                        )
                        VALUES (:id_org, :ticket_type, :dias_limite, :actualizado_por)
                        ON CONFLICT (id_organizacion, ticket_type) DO NOTHING
                        """
                    ),
                    {
                        "id_org": organization_id,
                        "ticket_type": ticket_type,
                        "dias_limite": dias_limite,
                        "actualizado_por": alia_user_id,
                    },
                )
        return True
    finally:
        engine.dispose()


def _parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Crea el primer usuario MASTER/MAESTRO en PQRS y ALIA."
    )
    parser.add_argument("--username", help="Username para PQRS")
    parser.add_argument("--password", help="Contraseña (mínimo 8 caracteres)")
    parser.add_argument("--email", help="Correo electrónico para ALIA")
    parser.add_argument("--full-name", help="Nombre completo")
    parser.add_argument(
        "--organization-id",
        default=os.environ.get("ORGANIZATION_ID")
        or settings.ORGANIZATION_ID
        or DEFAULT_ORGANIZATION_ID,
        help="UUID de la organización por defecto en ALIA",
    )
    parser.add_argument(
        "--organization-name",
        default=DEFAULT_ORGANIZATION_NAME,
        help="Nombre de la organización por defecto en ALIA",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = _parse_args(argv if argv is not None else [])
    print("=== Create unified MASTER user ===")

    username = (args.username or "").strip()
    if not username:
        username = input("Username del MASTER: ").strip()
    if not username:
        print("ERROR: el username no puede estar vacío.")
        return 1

    password = args.password or os.environ.get("MASTER_PASSWORD") or ""
    if not password:
        password = getpass.getpass("Password (mínimo 8 caracteres): ")
        if len(password) < 8:
            print("ERROR: la contraseña debe tener al menos 8 caracteres.")
            return 1
        confirm = getpass.getpass("Confirm password: ")
        if password != confirm:
            print("ERROR: las contraseñas no coinciden.")
            return 1
    elif len(password) < 8:
        print("ERROR: la contraseña debe tener al menos 8 caracteres.")
        return 1

    default_email = username if "@" in username else f"{username}@alia.local"
    email = (args.email or "").strip()
    if not email and not args.username:
        try:
            entered_email = input(f"Email para ALIA [{default_email}]: ").strip()
            email = entered_email or default_email
        except EOFError:
            email = default_email
    if not email:
        email = default_email

    full_name = (args.full_name or "").strip() or None
    if full_name is None and not args.username:
        try:
            full_name = input("Nombre completo (opcional): ").strip() or None
        except EOFError:
            full_name = None

    try:
        org_uuid = UUID(str(args.organization_id))
    except ValueError:
        print(f"ERROR: organization_id inválido: {args.organization_id!r}")
        return 1

    try:
        password_hash = hash_password(password)
        with SessionLocal() as db:
            existing = db.scalar(
                select(Funcionario).where(Funcionario.username == username)
            )
            if existing:
                print(f"ERROR: el username '{username}' ya existe.")
                return 1

            funcionario = Funcionario(
                username=username,
                hashed_password=password_hash,
                full_name=full_name or username,
                role=FuncionarioRole.MASTER,
                area_id=None,
                is_active=True,
            )
            db.add(funcionario)
            db.commit()
            db.refresh(funcionario)

            print(f"OK: MASTER '{username}' creado en pqrs_db.")
            print(f"    id: {funcionario.id}")
            print(f"    role: {funcionario.role.value}")

        try:
            _sync_master_to_alia(
                master_id=funcionario.id,
                email=email,
                full_name=full_name or username,
                password_hash=password_hash,
                organization_id=org_uuid,
                organization_name=args.organization_name,
            )
            print(
                f"OK: Usuario MAESTRO '{email}' y organización '{args.organization_name}' "
                f"({org_uuid}) sincronizados en ALIA (pqr_asistente)."
            )
        except Exception as sync_exc:
            print(
                f"WARN: MASTER creado en pqrs_db, pero no se pudo sincronizar con ALIA "
                f"(pqr_asistente): {sync_exc}"
            )
        return 0
    except Exception as exc:
        print(f"ERROR inesperado: {exc}")
        return 1


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
