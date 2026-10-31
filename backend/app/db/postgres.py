from contextlib import contextmanager
from typing import Optional, Callable
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, Session
from app.core.config import settings

_db_override: Optional[Callable] = None

def set_db_override(override_func: Optional[Callable]) -> None:
    """Permite fijar un contextmanager alternativo de BD (para tests unitarios en memoria)."""
    global _db_override
    _db_override = override_func

engine = create_engine(settings.database_url)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

@contextmanager
def get_db():
    if _db_override is not None:
        with _db_override() as db:
            yield db
        return

    db: Session = SessionLocal()
    try:
        yield db
    finally:
        db.close()
