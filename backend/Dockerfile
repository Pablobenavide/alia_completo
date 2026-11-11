# syntax=docker/dockerfile:1.7

# ---------- Base builder ----------
FROM python:3.12-slim AS builder-base

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

WORKDIR /build

RUN apt-get update && apt-get install -y --no-install-recommends \
        build-essential \
        libpq-dev \
    && rm -rf /var/lib/apt/lists/*


# ---------- Builder PQRS (imagen ligera para api-pqrs) ----------
FROM builder-base AS builder-pqrs

RUN python -m venv /opt/venv
ENV PATH="/opt/venv/bin:$PATH"

RUN python -m pip install --upgrade "pip>=26.0" "setuptools>=78.1.1" "wheel>=0.45"

COPY requirements.pqrs.txt constraints.txt ./
RUN pip install -r requirements.pqrs.txt -c constraints.txt \
    && pip install --upgrade "msgpack>=1.2.3" "urllib3>=2.8.0" "setuptools>=78.1.1"

RUN python -m spacy download es_core_news_md


# ---------- Runtime PQRS ----------
FROM python:3.12-slim AS pqrs

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PATH="/opt/venv/bin:$PATH"

RUN apt-get update \
    && apt-get install -y --no-install-recommends \
        libpq5 \
        curl \
        tini \
    && apt-get upgrade -y \
    && rm -rf /var/lib/apt/lists/*

COPY --from=builder-pqrs /opt/venv /opt/venv

RUN useradd --create-home --shell /bin/bash appuser
USER appuser
WORKDIR /app

COPY --chown=appuser:appuser app ./app
COPY --chown=appuser:appuser alembic ./alembic
COPY --chown=appuser:appuser alembic.ini ./alembic.ini
COPY --chown=appuser:appuser scripts ./scripts

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --start-period=20s --retries=3 \
    CMD curl -fsS http://localhost:8000/health || exit 1

ENTRYPOINT ["/usr/bin/tini", "--"]
CMD ["uvicorn", "app.modules.pqrs.main:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "2"]


# ---------- Builder unificado / ALIA (api-companero) ----------
FROM builder-base AS builder-runtime

RUN python -m venv /opt/venv
ENV PATH="/opt/venv/bin:$PATH"

RUN python -m pip install --upgrade "pip>=26.0" "setuptools>=78.1.1" "wheel>=0.45"

COPY requirements.txt constraints.txt ./
RUN pip install -r requirements.txt -c constraints.txt \
    && pip install --upgrade "msgpack>=1.2.3" "urllib3>=2.8.0" "setuptools>=78.1.1"

RUN python -c "import spacy; spacy.load('es_core_news_md')" || python -m spacy download es_core_news_md


# ---------- Runtime unificado / ALIA (target por defecto) ----------
FROM python:3.12-slim AS runtime

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PATH="/opt/venv/bin:$PATH"

RUN apt-get update \
    && apt-get install -y --no-install-recommends \
        libpq5 \
        curl \
        tini \
    && apt-get upgrade -y \
    && rm -rf /var/lib/apt/lists/*

COPY --from=builder-runtime /opt/venv /opt/venv

RUN useradd --create-home --shell /bin/bash appuser
USER appuser
WORKDIR /app

COPY --chown=appuser:appuser app ./app
COPY --chown=appuser:appuser alembic ./alembic
COPY --chown=appuser:appuser alembic.ini ./alembic.ini
COPY --chown=appuser:appuser scripts ./scripts

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --start-period=25s --retries=3 \
    CMD curl -fsS http://localhost:8000/ || exit 1

ENTRYPOINT ["/usr/bin/tini", "--"]
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
