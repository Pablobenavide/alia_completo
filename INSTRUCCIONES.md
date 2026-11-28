# Guía de Ejecución e Integración — ALIA + SmartPQRS (`integracion-final-smartpqrs`)

Esta guía describe cómo levantar en local el sistema integrado sobre la rama **`integracion-final-smartpqrs`** (creada desde `trazabilidad` con el tag de seguridad `pre-integracion-final`).

---

## 1. Requisitos previos

- **Python**: `3.12` (o `3.14` compatible con las dependencias del proyecto)
- **Node.js**: `20+` y `npm`
- **PostgreSQL**: instancia local activa en `localhost:5432` (por ejemplo, base de datos `ticket_db` para el módulo PQRS o la base configurada para ALIA)
- **Git**: estar posicionado en la rama de integración:

```bash
git checkout integracion-final-smartpqrs
```

---

## 2. Configuración e inicio del Backend (`backend/`)

### 2.1 Entorno virtual e instalación de dependencias

Crea un entorno virtual dedicado dentro de `backend/` e instala dependencias y el modelo NLP en español para el sanitizer (Presidio + spaCy):

```powershell
cd C:\alia_completo\backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
python -m spacy download es_core_news_md
```

> **Nota sobre `psycopg2` vs `psycopg`:**
> - El módulo PQRS (`app.modules.pqrs`) usa el driver `psycopg` (`postgresql+psycopg://...` en `DATABASE_URL`).
> - La app unificada completa de ALIA (`app.main:app` en `app/db/postgres.py`) usa URL `postgresql://...` por defecto (driver `psycopg2`, incluido en `requirements.txt` como `psycopg2-binary`), además de librerías como `python-jose` y `chromadb`. Por eso es importante instalar `backend/requirements.txt` completo si se desea ejecutar `app.main:app`.

### 2.2 Variables de entorno (`backend/.env`)

Asegura las variables requeridas por el módulo PQRS y ALIA en `backend/.env`:

```env
# --- Módulo PQRS ---
DATABASE_URL=postgresql+psycopg://postgres:TU_PASSWORD@localhost:5432/ticket_db
TEST_DATABASE_URL=postgresql+psycopg://postgres:TU_PASSWORD@localhost:5432/ticket_db
OPENAI_API_KEY=sk-...
AI_MODEL_NAME=gpt-4o-mini
JWT_SECRET_KEY=cambia-esta-clave-larga-en-produccion
JWT_REFRESH_SECRET_KEY=cambia-esta-clave-refresh-en-produccion
ORGANIZATION_ID=550e8400-e29b-41d4-a716-446655440000
CORS_ORIGINS=http://localhost:5173,http://127.0.0.1:5173,http://localhost:3000
PUBLIC_PQRS_RATE_LIMIT=10
PUBLIC_PQRS_RATE_LIMIT_WINDOW_SECONDS=60

# --- Módulo ALIA (si se ejecuta app.main:app completo) ---
POSTGRES_USER=postgres
POSTGRES_PASSWORD=TU_PASSWORD
POSTGRES_DB=ticket_db
POSTGRES_HOST=localhost
POSTGRES_PORT=5432
PQRS_API_BASE_URL=http://127.0.0.1:8001
MOUNT_PQRS_ROUTERS=true
```

> Si corres scripts desde PowerShell manualmente sin `pydantic-settings` cargando variables de shell, carga `.env` en tu sesión antes de ejecutar `alembic` o `uvicorn`.

### 2.3 Migraciones Alembic

Verifica que existe una sola cabeza (`b2c3d4e5f6a7`) y aplica las migraciones:

```powershell
cd C:\alia_completo\backend
alembic heads
# Salida esperada: b2c3d4e5f6a7 (head)

alembic upgrade head
```

> **Si usas una base `ticket_db` preexistente de SmartPQRS** que ya estaba en la revisión `b2c3d4e5f6a7` antes de incorporar las migraciones `b7d4e9f1a2c3` (`outbox_events`), `c8e5f2a1b4d6` (`tickets.organization_id`) y `d9f6a3b8c2e1` (`organizaciones`):
> ```powershell
> alembic downgrade d9f6a3b8c2e1
> alembic stamp a1b2c3d4e5f6
> alembic upgrade head
> ```

### 2.4 Levantar el servidor Backend en el puerto `8001`

**Opción A — Módulo PQRS standalone (incluye endpoints HU-15..HU-19, radicación pública, outbox `/api/v1/events/*` y compatibilidad `/api/v1/auth/*`):**

```powershell
cd C:\alia_completo\backend
uvicorn app.modules.pqrs.main:app --host 127.0.0.1 --port 8001 --reload
```

**Opción B — Backend completo ALIA + PQRS montado (`requirements.txt` completo + Postgres/Chroma ALIA configurados):**

```powershell
cd C:\alia_completo\backend
uvicorn app.main:app --host 127.0.0.1 --port 8001 --reload
```

Documentación interactiva Swagger disponible en:
- `http://127.0.0.1:8001/docs`

---

## 3. Configuración e inicio del Frontend (`frontend/`)

### 3.1 Instalación y variables de entorno (`frontend/.env`)

Verifica `frontend/.env`:

```env
VITE_API_URL=http://127.0.0.1:8001/api/v1
VITE_PQRS_API_URL=http://127.0.0.1:8002
```

Instala dependencias y arranca Vite en el puerto `5173`:

```powershell
cd C:\alia_completo\frontend
npm install
npm run dev
```

---

## 4. Rutas disponibles y Credenciales Demo

### 4.1 Rutas principales

| Tipo | Ruta | Descripción |
|---|---|---|
| Pública (sin login) | `http://localhost:5173/radicar` | Formulario público ciudadano de radicación PQRS (`POST /api/v1/pqrs/`) |
| Pública (sin login) | `http://localhost:5173/form/demo` | Alias público con parámetro de organización |
| Autenticación | `http://localhost:5173/login` | Inicio de sesión para funcionarios (Maestro / Supervisor / Analista) |
| Privada | `http://localhost:5173/summary` | Dashboard / Métricas (`GET /api/v1/dashboard/metricas`, alertas y estadísticas) |
| Privada | `http://localhost:5173/tickets` | Búsqueda, detalle HU-16 (timeline IA/HUMANO, SLA), reasignación de área (HU-15) y prioridad (HU-18) |
| Privada (`Supervisor` / `Maestro`) | `http://localhost:5173/auditoria` | Auditoría técnica IA (HU-17) |

### 4.2 Usuarios demo precargados en `funcionarios` (entorno local)

> Nota: En la pantalla `/login`, debes ingresar el correo en el campo usuario y **seleccionar en el selector el rol correspondiente** (`Maestro`, `Supervisor` o `Analista`).

| Rol en `/login` | Correo / Username | Contraseña | Alcance |
|---|---|---|---|
| **Maestro** | `maestro@alia.local` | `Maestro123!` | Acceso completo, métricas globales, reasignación, outbox (`/api/v1/events/*`) |
| **Supervisor** | `supervisor@alia.local` | `Supervisor123!` | Supervisión global, métricas, alertas y auditoría técnica IA (`/auditoria-ia`) |
| **Analista** | `analista@alia.local` | `Analista123!` | Tickets y métricas filtradas a su área (`ATENCION_USUARIO`) |

### 4.3 Crear nuevos usuarios `MASTER` desde CLI

```powershell
cd C:\alia_completo\backend
python -m scripts.create_master
```

(Desde ahí puedes crear funcionarios adicionales `SUPERVISOR` o `ANALISTA` usando el endpoint protegido `POST /api/auth/funcionarios` o `scripts/create_master.py`).

---

## 5. Verificación y Pruebas

```powershell
# Backend: pruebas unitarias + integración (incluye sanitizer, HU-15..HU-19, CORS y outbox)
cd C:\alia_completo\backend
pytest tests/ -v

# Frontend: linter y build de producción
cd C:\alia_completo\frontend
npm run lint
npm run build
```

---

## 6. Solución de problemas comunes (Troubleshooting)

1. **Error CORS en el navegador (`Access-Control-Allow-Origin` faltante):**
   - Verifica que `CORS_ORIGINS` en `backend/.env` incluya el origen exacto del navegador (`http://localhost:5173` y/o `http://127.0.0.1:5173`) y reinicia `uvicorn`.
   - Evita usar `*` cuando `allow_credentials=True`.

2. **Puertos ocupados (`8001` o `5173`):**
   - Si otro proceso usa el puerto en Windows:
     ```powershell
     Get-NetTCPConnection -LocalPort 8001,5173 -ErrorAction SilentlyContinue
     ```
   - Si cambias el puerto del backend, actualiza `VITE_API_URL` en `frontend/.env` y reinicia Vite.

3. **Error `no existe la columna «organization_id»` o tabla `outbox_events` faltante:**
   - Ocurre cuando la BD ya tenía la marca `b2c3d4e5f6a7` de una ejecución previa sin las 3 migraciones intermedias. Ejecuta la realineación descrita en la sección **2.3**.

4. **`ModuleNotFoundError: No module named 'psycopg2'` al intentar correr `app.main:app`:**
   - Indica que estás usando un entorno virtual incompleto (por ejemplo solo con dependencias de PQRS). Crea `.venv` limpio en `backend/` e instala `pip install -r requirements.txt`.

5. **El outbox `/api/v1/events/pending` devuelve `401` o `403`:**
   - Requiere un JWT con rol `MASTER` (o el token de servicio `sub="service-worker-pqrs-consumer"` generado por `pqrs_integration` con rol `MASTER` firmado con el mismo `JWT_SECRET_KEY`).

6. **Rate limit `429` al radicar PQRS públicas consecutivas:**
   - `POST /api/v1/pqrs/` limita por defecto a `10` solicitudes cada `60` segundos por IP (`PUBLIC_PQRS_RATE_LIMIT` y `PUBLIC_PQRS_RATE_LIMIT_WINDOW_SECONDS` en `.env`). Espera 1 minuto o ajusta el valor en desarrollo local.
