# Guía de Ejecución e Integración — ALIA + SmartPQRS (`integracion-final-smartpqrs`)

Esta guía describe cómo levantar en local el sistema completo unificado (backend **ALIA `app.main:app`** + módulo **PQRS** montado encima + frontend React 19 + ChromaDB persistente) sobre la rama **`integracion-final-smartpqrs`**.

---

## 1. Requisitos previos

- **Python**: `3.12+` (probado con `3.14.6`)
- **Node.js**: `20+` y `npm`
- **PostgreSQL**: instancia `15`/`16` local activa en `127.0.0.1:5432`
- **Driver PostgreSQL**:
  - **Windows:** `psycopg2-binary` (ya incluido en `backend/requirements.txt`) y `psycopg[binary]`
  - **Linux:** `libpq-dev` si se requiere compilación o `psycopg2-binary`
- **Git**: estar posicionado en la rama limpia de integración:

```bash
git checkout integracion-final-smartpqrs
```

---

## 2. Backend unificado ALIA + PQRS (`backend/`)

### 2.1 Entorno virtual e instalación de dependencias

```powershell
cd C:\alia_completo\backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
```

> `requirements.txt` ya incluye `psycopg2-binary`, `psycopg-binary`, `python-jose`, `chromadb`, `llama-index-*`, `sentence-transformers`, `spacy` + `es_core_news_md`, `presidio-analyzer`, `presidio-anonymizer`, `alembic`, `PyJWT`, `holidays-co-full` y `pytest-mock`.

### 2.2 Variables de entorno (`backend/.env`)

Configura `backend/.env` compartiendo la base de datos PostgreSQL local (`ticket_db`) entre ALIA y el módulo PQRS, más la persistencia local de ChromaDB y el polling de eventos outbox:

```env
# --- Módulo PQRS ---
PROJECT_NAME="Ticket Intelligent Triage API"
API_V1_STR=/api/v1
DATABASE_URL=postgresql+psycopg://postgres:TU_PASSWORD@localhost:5432/ticket_db
TEST_DATABASE_URL=postgresql+psycopg://postgres:TU_PASSWORD@localhost:5432/ticket_db
AI_PROVIDER=openai
OPENAI_API_KEY=sk-...
AI_MODEL_NAME=gpt-6-luna
JWT_SECRET_KEY=tu-secreto-minimo-32-caracteres
JWT_ALGORITHM=HS256
JWT_ACCESS_TOKEN_EXPIRE_MINUTES=60
JWT_REFRESH_SECRET_KEY=tu-secreto-refresh-minimo-32-caracteres
JWT_REFRESH_EXPIRE_DAYS=7
ORGANIZATION_ID=550e8400-e29b-41d4-a716-446655440000
CORS_ORIGINS=http://localhost:5173,http://127.0.0.1:5173,http://localhost:3000
PUBLIC_PQRS_RATE_LIMIT=10
PUBLIC_PQRS_RATE_LIMIT_WINDOW_SECONDS=60

# --- ALIA + RAG + Outbox Polling ---
POSTGRES_USER=postgres
POSTGRES_PASSWORD=TU_PASSWORD
POSTGRES_DB=ticket_db
POSTGRES_HOST=127.0.0.1
POSTGRES_PORT=5432
EXTERNAL_DATA_DATABASE_URL=postgresql://postgres:TU_PASSWORD@127.0.0.1:5432/ticket_db

CHROMA_HOST=127.0.0.1
CHROMA_PORT=8000
CHROMA_PERSIST_DIR=./chroma_data

LLM_PROVIDER=openai
LLM_API_KEY=sk-...
LLM_MODEL=gpt-6-luna
EMBEDDING_MODEL=sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2

JWT_EXPIRATION_MINUTES=60
JWT_REFRESH_EXPIRATION_HOURS=24

PQRS_API_BASE_URL=http://127.0.0.1:8001
PQRS_POLLING_ENABLED=true
PQRS_POLLING_INTERVAL_SECONDS=3.0
MOUNT_PQRS_ROUTERS=true
```

### 2.3 Migraciones SQL de ALIA y Alembic de PQRS

```powershell
cd C:\alia_completo\backend

# 1. Aplicar migraciones SQL de ALIA (001..021)
.\.venv\Scripts\python.exe app/db/migrate.py

# 2. Verificar cabeza única de Alembic y aplicar migraciones PQRS
.\.venv\Scripts\python.exe -m alembic heads
# Salida esperada: b2c3d4e5f6a7 (head)
.\.venv\Scripts\python.exe -m alembic upgrade head
```

> **Si usas una base `ticket_db` preexistente** que ya tenía `alembic_version = b2c3d4e5f6a7` sin las 3 revisiones previas (`outbox_events`, `tickets.organization_id`, `organizaciones`):
> ```powershell
> .\.venv\Scripts\python.exe -m alembic downgrade d9f6a3b8c2e1
> .\.venv\Scripts\python.exe -m alembic stamp a1b2c3d4e5f6
> .\.venv\Scripts\python.exe -m alembic upgrade head
> ```

### 2.4 Levantar el servidor completo en el puerto `8001`

```powershell
cd C:\alia_completo\backend
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8001 --reload
```

Swagger completo (ALIA + módulo PQRS montado) disponible en:
- `http://127.0.0.1:8001/docs`

---

## 3. Frontend React + Vite (`frontend/`)

Verifica `frontend/.env`:

```env
VITE_API_URL=http://127.0.0.1:8001/api/v1
VITE_PQRS_API_URL=http://127.0.0.1:8002
```

Instala dependencias y arranca Vite:

```powershell
cd C:\alia_completo\frontend
npm install
npm run dev
```

---

## 4. Rutas de prueba y Credenciales Demo

### 4.1 Rutas principales

| Ruta | Acceso | Descripción |
|---|---|---|
| `http://localhost:5173/radicar` | Pública (sin login) | Formulario ciudadano (`POST /api/v1/pqrs/`) |
| `http://localhost:5173/form/demo` | Pública (sin login) | Alias público por organización |
| `http://localhost:5173/login` | Pública | Inicio de sesión unificado (`/api/v1/auth/login`) |
| `http://localhost:5173/bandeja` | `Analista` | Bandeja de revisión y borradores IA (`GET /api/v1/review/borradores`) |
| `http://localhost:5173/tickets` | `Maestro` / `Supervisor` / `Analista` | Búsqueda, detalle HU-16 (timeline IA/HUMANO, SLA), reasignación de área/prioridad |
| `http://localhost:5173/auditoria` | `Supervisor` / `Maestro` | Auditoría técnica IA (HU-17) |
| `http://localhost:5173/summary` | `Maestro` | Dashboard Maestro + métricas PQRS |
| `http://localhost:5173/dashboard` | `Supervisor` | Dashboard Supervisor + alertas SLA |

### 4.2 Credenciales demo precargadas (sincronizadas en `usuario_sistema` y `funcionarios`)

> En `/login`, selecciona en el selector el **rol** correspondiente al correo ingresado:

| Rol en `/login` | Correo | Contraseña | Área asignada |
|---|---|---|---|
| **Maestro** | `maestro@alia.local` | `Maestro123!` | Global |
| **Supervisor** | `supervisor@alia.local` | `Supervisor123!` | Global |
| **Analista** | `analista@alia.local` | `Analista123!` | `FACTURACION` |
| **Analista** | `analista.facturacion@alia.local` | `Analista123!` | `FACTURACION` |

Para crear usuarios `MASTER` adicionales desde CLI en el módulo PQRS:

```powershell
cd C:\alia_completo\backend
.\.venv\Scripts\python.exe -m scripts.create_master
```

---

## 5. Verificación y Pruebas

```powershell
# Pruebas unitarias + integración del módulo PQRS
cd C:\alia_completo\backend
.\.venv\Scripts\python.exe -m pytest tests/ -v

# Frontend lint y build
cd C:\alia_completo\frontend
npm run lint
npm run build
```

---

## 6. Troubleshooting

1. **`psycopg2` en Windows:** usa `psycopg2-binary` (incluido en `requirements.txt`). No requiere instalar PostgreSQL dev headers ni MSVC para compilar `psycopg2` desde fuente.
2. **Persistencia de ChromaDB en local sin Docker:** define `CHROMA_PERSIST_DIR=./chroma_data` en `backend/.env` para usar `chromadb.PersistentClient`. Si corres el contenedor `chromadb` de `docker-compose.yml`, deja vacío `CHROMA_PERSIST_DIR` y usa `CHROMA_HOST`/`CHROMA_PORT`.
3. **CORS en el navegador:** asegúrate de incluir en `CORS_ORIGINS` el origen exacto (`http://localhost:5173`, `http://127.0.0.1:5173`) y reinicia `uvicorn`. No uses `*` cuando `allow_credentials=True`.
4. **Error de columnas faltantes en `external_system` o tabla `auth_session`:** ejecuta siempre `python app/db/migrate.py` para aplicar hasta la migración `021_external_system_columns.sql` y `alembic upgrade head` para el esquema PQRS.
5. **Borradores IA en `/bandeja` tras radicar en `/radicar`:** verifica que `PQRS_POLLING_ENABLED=true` y `PQRS_API_BASE_URL=http://127.0.0.1:8001` estén activos en `backend/.env` para que el worker consuma `outbox_events` (`PQRS_CREADA`), ejecute el Motor RAG y asigne el borrador en `response_draft`.
6. **Rate limit `429` en `POST /api/v1/pqrs/`:** el límite por defecto es `10` peticiones cada `60` segundos por IP (`PUBLIC_PQRS_RATE_LIMIT`).
