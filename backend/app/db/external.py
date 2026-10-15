from contextlib import contextmanager

from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import settings

external_engine = create_engine(
    settings.external_data_url,
    pool_pre_ping=True,
    pool_size=5,
    max_overflow=10,
)
ExternalSessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=external_engine,
)


@contextmanager
def get_external_db():
    db: Session = ExternalSessionLocal()
    try:
        yield db
    finally:
        db.close()
