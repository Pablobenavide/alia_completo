# ALIA + Sistema Inteligente PQRS (Monolito Modular)

Sistema unificado de recepción, clasificación, sanitización de PII, cálculo de SLA y asistencia inteligente con RAG para la gestión integral de Peticiones, Quejas, Reclamos y Sugerencias (PQRS).

La plataforma combina dos módulos desacoplados que operan sobre una red Docker interna (`pqrs-shared-network`) con bases de datos PostgreSQL separadas (`pqrs_db` y `pqr_asistente`), autenticación JWT unificada y comunicación dual mediante **Outbox Pattern** + **HTTP interno**:

- **Módulo PQRS (`api-pqrs` — `http://127.0.0.1:8002`)**: Recepción y triaje de PQRS, sanitización automática de PII con Presidio, clasificación con IA, cálculo de SLA, gestión de tickets, auditoría de cambios y publicación de eventos `PQRS_CREADA` en `outbox_events`.
- **Módulo ALIA (`api-companero` — `http://127.0.0.1:8001`)**: Consumo durable de PQRS (`/api/v1/intake/pqr` y worker Outbox), indexación vectorial en ChromaDB, recuperación normativa RAG, generación/revisión de borradores de respuesta y trazabilidad completa.
- **Frontend Unificado (`frontend/` — `http://127.0.0.1:5173`)**: Aplicación React + Vite conectada a ALIA (`http://127.0.0.1:8001/api/v1`) con autenticación unificada y seguimiento de tickets PQRS.

---

## Arquitectura y Comunicación entre Módulos

```text
   ┌───────────────────────────┐
   │  Frontend React + Vite    │
   │  http://127.0.0.1:5173    │
   └─────────────┬─────────────┘
                 │ JWT Compartido (JWT_SECRET_KEY / HS256)
        ┌────────┴─────────┐
        ▼                  ▼
┌───────────────────┐  ┌──────────────────────────────────┐
│ api-companero     │  │ api-pqrs                         │
│ ALIA (:8001)      │◄─┤ Módulo PQRS (:8002)              │
│                   │  │ POST /api/v1/intake/pqr          │
│ Worker Outbox ────┼──► GET  /api/v1/events/pending      │
│ (cada 10s)        │──► POST /api/v1/events/{id}/ack     │
└────────┬──────────┘  └────────────────┬─────────────────┘
         │                              │
   ┌─────┴───────────────┐              ▼
   ▼                     ▼      ┌───────────────┐
┌──────────────┐  ┌──────────┐  │ postgres:16   │
│ ChromaDB     │  │postgres: │  │ DB: pqrs_db   │
│ (:8000)      │  │pqr_asist.│  └───────────────┘
└──────────────┘  └──────────┘
```

- **Patrón Outbox + HTTP interno**: Al crear una PQRS (`POST /api/v1/pqrs/`), PQRS persiste el ticket y un evento en `outbox_events`, notifica de forma tolerante a fallos a `POST http://api-companero:8000/api/v1/intake/pqr` (con `X-API-Key` y PII sanitizada), y ALIA confirma/recupera eventos pendientes mediante `GET /api/v1/events/pending` y `POST /api/v1/events/{event_id}/ack`.
- **Aislamiento de bases de datos**: `pqrs_db` y `pqr_asistente` se mantienen estrictamente separadas dentro de PostgreSQL 16 (sin tablas compartidas entre módulos).
- **Seguridad y Autenticación Unificada**: Ambos módulos firman y verifican tokens con la misma clave `JWT_SECRET_KEY`, aplican normalización de roles (`MASTER`/`MAESTRO`, `SUPERVISOR`, `ANALISTA`), blacklist de access tokens en logout, rotación de refresh tokens con detección de reuso y CORS explícito por entorno.

Para contratos detallados de payloads, matriz de roles/permisos y troubleshooting, consulta [INTEGRATION.md](./INTEGRATION.md).

---

## Requisitos Previos

- **Docker** y **Docker Compose v2+**
- **Python 3.12+** (para pruebas locales en host o scripts fuera de contenedor)
- **Node.js 18+ / npm 10+** (para ejecutar o compilar `frontend/`)
- **OpenAI API Key** (o endpoint compatible mediante `AI_PROVIDER` / `AI_BASE_URL`)

---

## Guía de Inicio Rápido

### 1. Configurar variables de entorno

Copia las plantillas de ejemplo (sin versionar archivos `.env` reales):

```bash
cp docker-compose.env.example .env
cp backend/.env.example backend/.env
cp frontend/.env.example frontend/.env
```

Edita `.env` (y `backend/.env` si ejecutas tests en host) definiendo contraseñas robustas, `OPENAI_API_KEY`, `JWT_SECRET_KEY` (>= 32 caracteres, idéntica en ambos servicios), `JWT_REFRESH_SECRET_KEY` y `COMPANERO_API_KEY`. Mantén `ORGANIZATION_ID=550e8400-e29b-41d4-a716-446655440000`.

### 2. Levantar toda la plataforma con Docker Compose

```bash
docker compose up -d --build
```

Verifica el estado y salud de los servicios:

```bash
docker compose ps
curl http://127.0.0.1:8001/
curl http://127.0.0.1:8002/health
```

### 3. Crear el primer usuario MASTER/MAESTRO unificado

Ejecuta el script interactivo dentro de `api-pqrs` (crea el usuario en `pqrs_db.funcionarios` y sincroniza `Organización Demo`, `usuario_sistema` con rol `MAESTRO` y `sla_config` en `pqr_asistente`):

```bash
docker compose exec -it api-pqrs python scripts/create_master.py
```

También soporta ejecución no interactiva pasando `--username`, `--email`, `--full-name` y variable `MASTER_PASSWORD` / `--password`.

### 4. Iniciar sesión y probar creación de PQRS

1. Obtén un JWT unificado desde cualquiera de los dos módulos (ej. ALIA en `POST http://127.0.0.1:8001/api/v1/auth/login` o PQRS en `POST http://127.0.0.1:8002/api/auth/login`).
2. Crea una PQRS enviando el token Bearer a `POST http://127.0.0.1:8002/api/v1/pqrs/`.

### 5. Levantar el Frontend (React + Vite)

```bash
cd frontend
npm install
npm run dev
```

Abre `http://127.0.0.1:5173` en tu navegador e inicia sesión con las credenciales creadas en el paso 3.

---

## Estructura de Directorios

```text
alia_completo/
├── backend/
│   ├── alembic/                    # Migraciones Alembic del módulo PQRS (pqrs_db)
│   ├── app/
│   │   ├── api/v1/endpoints/       # Routers FastAPI de ALIA (auth, intake, search, users, etc.)
│   │   ├── core/                   # Configuración, eventos y seguridad de ALIA
│   │   ├── db/migrations/          # Migraciones SQL de ALIA (001..020 en pqr_asistente)
│   │   ├── modules/
│   │   │   ├── pqrs/               # Módulo PQRS reubicado (models, routers, services, schemas)
│   │   │   ├── intake/             # Recepción HTTP /api/v1/intake/pqr en ALIA
│   │   │   ├── pqrs_integration/   # Worker Outbox y cliente HTTP PQRS -> ALIA
│   │   │   ├── rag/ / knowledge/   # Indexación vectorial y consulta normativa
│   │   │   └── security/           # JWT, dependencias RBAC y permisos de ALIA
│   │   └── main.py                 # Entrypoint FastAPI de ALIA
│   ├── scripts/
│   │   ├── create_master.py        # Bootstrap unificado MASTER (PQRS + ALIA)
│   │   └── ensure_db.py            # Asegura creación de pqrs_db al arrancar Compose
│   ├── tests/                      # Suite de tests de PQRS e integración E2E modular
│   ├── Dockerfile                  # Targets multi-stage: runtime (ALIA) y pqrs (api-pqrs)
│   └── .env.example
├── frontend/                       # SPA React 19 + Vite (:5173)
│   ├── src/
│   └── .env.example
├── docker-compose.yml              # Orquestación: postgres, pgadmin, chromadb, api-companero, api-pqrs
├── docker-compose.env.example      # Plantilla de entorno para Docker Compose
├── INTEGRATION.md                  # Arquitectura detallada, contratos JSON, RBAC y troubleshooting
└── README.md
```

---

## Puertos y Servicios Principales

| Servicio / Contenedor | URL Local | Descripción |
| :--- | :--- | :--- |
| Frontend (`frontend`) | `http://127.0.0.1:5173` | Interfaz web React + Vite |
| ALIA (`api-companero` / `alia_api`) | `http://127.0.0.1:8001` | API ALIA, Swagger (`/docs`), login (`/api/v1/auth/login`), `/api/v1/intake/pqr`, `/api/v1/tickets` |
| PQRS (`api-pqrs` / `alia_pqrs_api`) | `http://127.0.0.1:8002` | API PQRS, Swagger (`/docs`), login (`/api/auth/login`), `/api/v1/pqrs/`, `/api/v1/events/*`, `/health` |
| ChromaDB (`pqr_chromadb`) | `http://127.0.0.1:8000` | Base vectorial de conocimiento normativo |
| PostgreSQL 16 (`pqr_postgres`) | `127.0.0.1:${POSTGRES_PORT_HOST:-5433}` | Bases separadas: `pqr_asistente`, `pqrs_db`, `pqr_empresa_externa` |
| pgAdmin 4 (`pqr_pgadmin`) | `http://127.0.0.1:5050` | Administración visual de PostgreSQL |

---

## Ejecución de Tests

### Suite del Módulo PQRS e Integración Modular (`backend/tests`)

Requiere que `TEST_DATABASE_URL` en `backend/.env` apunte a una base de pruebas distinta a `DATABASE_URL`:

```bash
cd backend
pytest tests/ -v
```

### Suite de ALIA (`backend/app/tests`)

Ejecutable dentro del contenedor `api-companero`:

```bash
docker compose exec api-companero python -m pytest app/tests -v
```

---

## Documentación Adicional

Consulta [INTEGRATION.md](./INTEGRATION.md) para ver:
- Contrato completo del payload HTTP entre `companero_client.py` y `/api/v1/intake/pqr`.
- Detalles de autenticación unificada, rotación de refresh tokens, blacklist de access tokens y rate limiting.
- Matriz completa de roles y permisos (`MASTER` / `MAESTRO`, `SUPERVISOR`, `ANALISTA`).
- Checklist de seguridad y guía de resolución de problemas (troubleshooting).
