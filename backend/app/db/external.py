"""Conexión y gestión de sesiones para la base de datos externa de la empresa.

Esta base de datos simula los sistemas empresariales externos (ERP, CRM, Facturación)
y se conecta independientemente de la base transaccional principal del sistema PQR.
"""

from contextlib import contextmanager
from typing import Callable, Optional

from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import settings

_external_db_override: Optional[Callable] = None


def set_external_db_override(override_func: Optional[Callable]) -> None:
    """Permite fijar un contextmanager alternativo de BD externa (para pruebas unitarias)."""
    global _external_db_override
    _external_db_override = override_func


def _build_external_engine():
    url = settings.external_data_url
    if url.startswith("sqlite"):
        return create_engine(url, connect_args={"check_same_thread": False})
    return create_engine(
        url,
        pool_pre_ping=True,
        pool_size=5,
        max_overflow=10,
    )


external_engine = _build_external_engine()
ExternalSessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=external_engine,
)


@contextmanager
def get_external_db():
    if _external_db_override is not None:
        with _external_db_override() as db:
            yield db
        return

    db: Session = ExternalSessionLocal()
    try:
        yield db
    finally:
        db.close()
