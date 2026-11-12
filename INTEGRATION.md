# Integración Modular: Sistema Inteligente PQRS + ALIA

Este documento describe la arquitectura unificada de **monolito modular orientado a eventos** en `C:/alia_completo`, integrando el módulo **PQRS** (`app.modules.pqrs`) junto con los módulos existentes de **ALIA** sin alterar la lógica de negocio ni acoplar modelos entre módulos.

---

## 1. Estructura de Directorios

```text
C:/alia_completo/
├── docker-compose.yml                  # Orquestación unificada (red pqrs-shared-network)
├── docker-compose.pqrs.yml             # Copia de referencia del compose original de PQRS
├── docker-compose.env.example          # Plantilla de variables para Docker Compose
├── INTEGRATION.md                      # Esta guía
├── frontend/                           # Frontend React + Vite de ALIA (puerto API 8001)
└── backend/
    ├── Dockerfile                      # Multi-target: 'pqrs' (api-pqrs) y 'runtime' (api-companero)
    ├── requirements.txt                # Dependencias unificadas (ALIA + PQRS)
    ├── requirements.pqrs.txt           # Dependencias ligeras específicas del runtime PQRS
    ├── requirements-dev.txt            # Herramientas de pruebas (pytest, pytest-cov, pytest-mock)
    ├── constraints.txt                 # Pines de seguridad para dependencias transitivas
    ├── pytest.ini                      # Configuración de pytest (app/tests y marcadores unit/integration)
    ├── alembic.ini                     # Configuración Alembic para PQRS
    ├── alembic/                        # Migraciones Alembic de PQRS (esquema pqrs_db)
    ├── scripts/
    │   ├── create_master.py            # Bootstrap del primer usuario MASTER en PQRS
    │   ├── ensure_db.py                # Crea la BD pqrs_db si no existe antes de migrar
    │   ├── diagnose_companero_payload.py
    │   └── diagnose_sanitizer.py
    ├── tests/                          # Suite de pruebas unitarias e integración del módulo PQRS
    │   ├── conftest.py
    │   ├── fixtures/
    │   ├── unit/
    │   └── integration/
    │       ├── ...
    │       └── test_modular_monolith_e2e.py
    └── app/
        ├── main.py                     # Punto de entrada único (ALIA + montaje opcional PQRS vía MOUNT_PQRS_ROUTERS)
        ├── api/                        # Routers REST de ALIA (/api/v1/*)
        ├── core/                       # Configuración, EventBus y Outbox propios de ALIA
        ├── db/                         # Conexión PostgreSQL, ChromaDB y migraciones SQL de ALIA
        │   ├── docker_init/01-init-multiple-databases.sql
        │   └── migrations/             # Migraciones SQL (001..019) para pqr_asistente
        ├── jobs/                       # Scheduler de prioridades de ALIA
        ├── models/                     # Modelos de datos de ALIA
        ├── schemas/                    # Esquemas Pydantic de ALIA
        ├── tests/                      # Suite de pruebas existente de ALIA
        └── modules/
            ├── pqrs/                   # <-- Módulo PQRS autocontenido (reubicado intacto)
            │   ├── main.py             # Entrypoint standalone de PQRS + include_pqrs_routers()
            │   ├── core/               # Config (Pydantic), database (SQLAlchemy), security, auth_deps
            │   ├── models/             # Ticket, Claimant, Area, AIAudit, OutboxEvent, Funcionario, Organizacion
            │   ├── routers/            # auth, health, ticket, area, audit, stats, alert, events, integration, organizacion
            │   ├── schemas/            # Esquemas Pydantic de PQRS y contratos de eventos
            │   └── services/           # Clasificador IA + heurístico, Presidio sanitizer, SLA, companero_client
            ├── pqrs_integration/       # Consumidor Outbox en ALIA (PQRSClient, PQRSProcessingService, worker)
            ├── intake/                 # Recepción HTTP y encolado interno de ALIA
            ├── compliance/             # Detección PII / Ley 1581 en ALIA
            ├── assignment/             # Asignación automática de analistas
            ├── organization/           # Multi-tenancy y API keys por organización
            ├── security/               # Autenticación JWT y RBAC de ALIA
            └── ...                     # alerts, business_context, dashboard, knowledge, metrics, persistence, rag, reports, search
```

### Aislamiento y Bases de Datos (Opción B)

Cada módulo mantiene su propia base de datos en PostgreSQL (`postgres:16`), inicializadas mediante `backend/app/db/docker_init/01-init-multiple-databases.sql` y `backend/scripts/ensure_db.py`:

- **`pqr_asistente`**: Base de datos de **ALIA** (migrada con `python -m app.db.migrate`).
- **`pqr_empresa_externa`**: Base de datos externa simulada de ALIA (`EXTERNAL_DATA_DATABASE_URL`).
- **`pqrs_db`**: Base de datos exclusiva del módulo **PQRS** (migrada con `alembic upgrade head`).
- **`pqrs_db_test`** (o `ticket_db_test` local): Base de datos dedicada para tests de integración PQRS.

`app.modules.pqrs` **no** importa modelos, repositorios ni routers de ALIA.

---

## 2. Endpoints de Ambos Módulos

### Módulo PQRS (`api-pqrs` — host `http://localhost:8002`, interno `http://api-pqrs:8000`)

| Método | Ruta | Descripción |
| --- | --- | --- |
| `GET` | `/` | Estado básico de la API PQRS |
| `GET` | `/health` | Healthcheck del contenedor `api-pqrs` |
| `POST` | `/api/auth/login` | Inicio de sesión JSON (`username`, `password`) |
| `POST` | `/api/auth/refresh` | Rotación de refresh token |
| `POST` | `/api/auth/logout` | Cierre de sesión y revocación |
| `GET` | `/api/auth/me` | Perfil del funcionario autenticado |
| `POST` | `/api/auth/funcionarios` | Creación de funcionarios (rol `MASTER`) |
| `POST` | `/api/v1/pqrs/` | Crear y clasificar PQRS, sanitizar PII, publicar outbox y enviar a ALIA |
| `GET` | `/api/v1/pqrs/` | Listar tickets con paginación y filtros |
| `GET` | `/api/v1/pqrs/alerts` | Alertas de vencimiento SLA |
| `GET` | `/api/v1/pqrs/stats` | Estadísticas de clasificación (`openai` / `heuristic` / `fallback`) |
| `POST` | `/api/v1/pqrs/classify-poc` | Endpoint PoC de clasificación |
| `GET` | `/api/v1/pqrs/{tracking_number}/audit` | Auditoría IA de un ticket |
| `PATCH` | `/api/v1/pqrs/{tracking_number}/tipo` | Corrección de tipo y recálculo de SLA |
| `GET` / `POST` | `/api/v1/areas/` | Listar y crear áreas |
| `GET` / `PATCH` | `/api/v1/areas/{area_id}` | Consultar y actualizar área |
| `GET` | `/api/v1/events/pending` | Eventos `PQRS_CREADA` pendientes de consumo |
| `POST` | `/api/v1/events/{event_id}/ack` | Confirmación (ACK) de evento procesado |
| `POST` | `/api/v1/integration/companero/resend/{tracking_number}` | Reenvío manual de PQRS hacia ALIA |
| `GET` | `/api/v1/organizaciones/active` | Organización activa en PQRS |

### Módulo ALIA (`api-companero` — host `http://localhost:8001`, interno `http://api-companero:8000`)

> **Nota sobre puertos:** En el host, `chromadb` usa el puerto `8000`, `api-companero` (ALIA) usa `8001` (matching `frontend/src/services/apiClient.js`), y `api-pqrs` usa `8002`. Dentro de la red Docker `pqrs-shared-network`, ambos backends escuchan en `:8000`.

| Prefijo | Principales Endpoints |
| --- | --- |
| `/` | `GET /` (healthcheck de `api-companero`) |
| `/api/v1/auth` | `POST /login`, `POST /refresh`, `POST /logout`, `GET /me`, `POST /registro-maestro`, flujo de restablecimiento de contraseña |
| `/api/v1/intake` | `POST /pqr` (ingesta con `X-API-Key` o Bearer), `/bandeja`, `/borradores`, `/pqr/{tracking_number}/estado`, `/pqr/{tracking_number}/historial`, `/recalcular-prioridades`, `/respuestas/{id_response}/aprobar`, `/respuestas/{id_response}/edicion` |
| `/api/v1/recepcion` | `POST /pqr` y endpoints espejo de recepción |
| `/api/v1/organizations` | `POST /alta-maestro`, `/me`, `/me/api-key`, `/me/api-key/regenerar`, `/me/areas`, `/me/configuracion-envio-email`, `/me/marco-regulatorio` y variantes `/{id_organizacion}/*` |
| `/api/v1/knowledge` | `/formatos-soportados`, `/marco-normativo/cargar`, `/organizacion/documento/cargar`, listado y gestión de documentos |
| `/api/v1/knowledge-base` | `POST /buscar-contexto`, `POST /generar-borrador` |
| `/api/v1/templates` | CRUD de plantillas y `POST /renderizar` |
| `/api/v1/users` | Gestión de usuarios, analistas, supervisores y asignaciones |
| `/api/v1/sla-config` | `GET` / `PUT /sla-config`, `GET /sla-config/historial` |
| `/api/v1/tickets` | `GET /tickets`, `/tickets/historial`, `/tickets/{tracking_number}`, `/tickets/{tracking_number}/historial` |
| `/api/v1/review` | Revisión, edición y envío de respuestas |
| `/api/v1/persistence` | `POST /primer-borrador`, `POST /solicitud-borrador`, `GET /borrador/{id_pqr}`, `GET /trazabilidad/{tracking_number}` |
| `/api/v1/search` | `GET /search`, `GET /search/tickets/{tracking_number}` |
| `/api/v1/dashboard` | Indicadores maestro y supervisor |
| `/api/v1/metrics` | Métricas de uso LLM, borrador y organización |

Además, si se ejecuta el punto de entrada único `uvicorn app.main:app` con las variables de ambos módulos y `MOUNT_PQRS_ROUTERS=true`, monta tanto los routers de ALIA como los de PQRS sin colisiones de rutas.

---

## 3. Flujo de Comunicación (Outbox + HTTP Interno)

```text
Cliente ─▶ POST /api/v1/pqrs/ (api-pqrs)
              │
              ├─ 1. Sanitización PII (Presidio + spaCy) ─▶ máscaras [MASKED_*]
              ├─ 2. Clasificación IA/heurística + cálculo SLA (Ley 1755)
              ├─ 3. Transacción atómica en pqrs_db:
              │     • tickets (con organization_id)
              │     • ai_audits (sanitized_text)
              │     • outbox_events (event_type = "PQRS_CREADA", processed = false)
              │
              ├─ 4A. Llamada HTTP interna síncrona (companero_client.py):
              │      POST http://api-companero:8000/api/v1/intake/pqr
              │      Header: X-API-Key: <COMPANERO_API_KEY>
              │      Body: ticket_type, priority, department_code, text ([MASKED_*]),
              │            tracking_number, external_reference, client_name,
              │            client_email, due_date, decision_justification
              │      ──▶ Respuesta 201 Created en ALIA (pqr_request.id_organizacion resuelto por API Key)
              │
              └─ 4B. Entrega garantizada por Outbox (worker de polling en api-companero):
                     • Poller firma JWT de servicio (sub="service-worker-pqrs-consumer",
                       role="MASTER", typ="access") con el JWT_SECRET_KEY compartido.
                     • GET  http://api-pqrs:8000/api/v1/events/pending  ──▶ 200 OK
                     • PQRSProcessingService valida área, organization_id y texto sanitizado,
                       inserta o verifica idempotencia en (id_organizacion, tracking_number)
                       y processed_external_events.
                     • POST http://api-pqrs:8000/api/v1/events/{event_id}/ack ──▶ 200 OK
                       (marca outbox_events.processed = true)
```

### Confianza Mutua JWT y Autenticación Unificada

- Ambos módulos comparten `JWT_SECRET_KEY` (>= 32 caracteres) y algoritmo `HS256`.
- El login unificado (`POST http://127.0.0.1:8001/api/v1/auth/login` en ALIA y `POST http://127.0.0.1:8002/api/auth/login` en PQRS) acepta `email` o `username` junto con `password`, valida contra `usuario_sistema` (ALIA) o `funcionarios` (PQRS), y emite `access_token`, `refresh_token`, `role`, `user_id` y `organization_id`.
- Los tokens de acceso emitidos por cualquier módulo son aceptados de forma cruzada por el middleware de ambos servicios (`obtener_usuario_actual` / `get_current_user`), normalizando `MASTER` ↔ `MAESTRO`, rechazando tokens `refresh` (`typ`/`token_type != "access"`) y validando revocación/blacklist (`revoked_access_tokens` + `auth_session` en ALIA, `token_blacklist` en PQRS).

Ambos servicios comparten exactamente el mismo `JWT_SECRET_KEY` (mínimo 32 caracteres exigido por ALIA) y `JWT_ALGORITHM=HS256`. El router `app/modules/pqrs/routers/events.py` acepta tanto tokens de usuarios `MASTER` registrados en `funcionarios` como el token de servicio firmado por `PQRSClient` con `sub="service-worker-pqrs-consumer"`, `role="MASTER"` y `typ="access"`.

---

## 4. Cómo Levantar el Sistema Completo (`docker compose up -d`)

1. **Preparar las variables de entorno en la raíz del repositorio (`C:/alia_completo/.env`):**

   ```bash
   cp docker-compose.env.example .env
   ```

   Edita `.env` con tus credenciales reales (`OPENAI_API_KEY`, `POSTGRES_PASSWORD`, `JWT_SECRET_KEY`, `JWT_REFRESH_SECRET_KEY`, `PGADMIN_DEFAULT_PASSWORD`, `COMPANERO_API_KEY`).

   > Si en tu máquina el puerto `5433` está ocupado por otro PostgreSQL local, define `POSTGRES_PORT_HOST=5434` en `.env`.

2. **Construir y levantar toda la pila:**

   ```bash
   docker compose up -d --build
   ```

3. **Servicios levantados en la red `pqrs-shared-network`:**
   - `postgres` (`pqr_postgres`): Puerto host `127.0.0.1:${POSTGRES_PORT_HOST:-5433}:5432`
   - `chromadb` (`pqr_chromadb`): Puerto host `127.0.0.1:8000:8000`
   - `api-companero` (`alia_api`): Puerto host `127.0.0.1:8001:8000`
   - `api-pqrs` (`alia_pqrs_api`): Puerto host `127.0.0.1:8002:8000`
   - `pgadmin` (`pqr_pgadmin`): Puerto host `127.0.0.1:5050:80`

4. **Verificar estado y salud:**

   ```bash
   docker compose ps
   curl http://127.0.0.1:8001/
   curl http://127.0.0.1:8002/health
   ```

---

## 5. Variables de Entorno Necesarias

### Para Docker Compose (`.env` en la raíz, basado en `docker-compose.env.example`)

| Variable | Uso | Ejemplo / Valor |
| --- | --- | --- |
| `POSTGRES_USER` | Usuario de PostgreSQL | `pqr_admin` |
| `POSTGRES_PASSWORD` | Contraseña de PostgreSQL | `replace-with-strong-password` |
| `POSTGRES_DB` | Base de datos de ALIA | `pqr_asistente` |
| `PQRS_DB` | Base de datos de PQRS | `pqrs_db` |
| `POSTGRES_PORT_HOST` | Puerto Postgres expuesto en el host | `5433` (o `5434` si `5433` está ocupado) |
| `EXTERNAL_DATA_DATABASE_URL` | BD externa simulada de ALIA | `postgresql://pqr_admin:<pass>@postgres:5432/pqr_empresa_externa` |
| `PGADMIN_DEFAULT_EMAIL` | Email de acceso a pgAdmin | `admin@example.com` |
| `PGADMIN_DEFAULT_PASSWORD` | Contraseña de pgAdmin | `replace-with-pgadmin-password` |
| `OPENAI_API_KEY` / `LLM_API_KEY` | Clave API de OpenAI | `sk-...` |
| `AI_PROVIDER` / `LLM_PROVIDER` | Proveedor LLM | `openai` |
| `AI_MODEL_NAME` / `LLM_MODEL` | Modelo LLM a usar | `gpt-4o` |
| `EMBEDDING_MODEL` | Modelo de embeddings de ALIA | `sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2` |
| `JWT_SECRET_KEY` | Secreto JWT compartido (>= 32 chars) | `<secreto-aleatorio-32+-chars>` |
| `JWT_REFRESH_SECRET_KEY` | Secreto JWT de refresh para PQRS | `<otro-secreto-aleatorio>` |
| `JWT_ALGORITHM` | Algoritmo de firma JWT | `HS256` |
| `COMPANERO_API_URL` | URL interna de ALIA desde PQRS | `http://api-companero:8000` |
| `COMPANERO_API_KEY` | API Key de la organización en ALIA | `<org-api-key>` |
| `COMPANERO_API_ENABLED` | Habilitar envío HTTP hacia ALIA | `true` |
| `COMPANERO_API_TIMEOUT_SECONDS` | Timeout HTTP hacia ALIA | `5` |
| `PQRS_API_BASE_URL` | URL interna de PQRS desde ALIA | `http://api-pqrs:8000` |
| `PQRS_POLLING_ENABLED` | Habilitar worker outbox en ALIA | `true` |
| `PQRS_POLLING_INTERVAL_SECONDS` | Intervalo de polling outbox | `10.0` |
| `PQRS_SERVICE_TOKEN` | Token fijo opcional (si vacío, ALIA genera JWT `MASTER`) | `""` |

### Para ejecución local / tests (`backend/.env`, basado en `backend/.env.example`)

Incluye además `DATABASE_URL` (hacia `pqrs_db`) y `TEST_DATABASE_URL` (hacia la BD exclusiva de pruebas, distinta de `DATABASE_URL`).

---

## 6. Cómo Ejecutar los Tests

### Suite del módulo PQRS (unitarias + integración + E2E modular)

Desde `C:/alia_completo/backend` (asegurando que `TEST_DATABASE_URL` apunte a una base PostgreSQL exclusiva de pruebas en `backend/.env`):

```bash
cd backend
pytest tests/ -v
```

Solo unitarias (sin base de datos):

```bash
pytest tests/unit/ -v
```

Solo el flujo end-to-end entre módulos y confianza mutua JWT:

```bash
pytest tests/integration/test_modular_monolith_e2e.py -v
```

### Tests de integración de ALIA (dentro del contenedor `api-companero`)

```bash
docker compose exec -T api-companero python -m pytest \
  app/tests/test_pqrs_integration.py \
  app/tests/test_hu20_modulo_recepcion.py \
  app/tests/test_event_driven_architecture.py -v
```

---

## 7. Crear el Primer Usuario MASTER y Sincronizar Organización

### A. Bootstrap unificado en un solo paso (`PQRS` + `ALIA`)

Ejecuta el script interactivo dentro del contenedor `api-pqrs`:

```bash
docker compose exec -it api-pqrs python scripts/create_master.py
```

O en entorno local (con `backend/.env` configurado):

```bash
cd backend
python scripts/create_master.py
```

Este comando:
1. Crea el usuario con rol `MASTER` en `pqrs_db.funcionarios` sin contraseñas hardcodeadas.
2. Crea o actualiza `Organización Demo` (`550e8400-e29b-41d4-a716-446655440000`) en `pqr_asistente.organizacion` vinculando `COMPANERO_API_KEY` si está definida en `.env`.
3. Crea o sincroniza el usuario equivalente con rol `MAESTRO` en `pqr_asistente.usuario_sistema` (reutilizando el mismo `UUID` y hash bcrypt) junto con la configuración SLA base (`15` días por tipo en `pqr_asistente.sla_config`).

Luego autentícate indistintamente en cualquiera de los dos módulos:

```bash
# Vía ALIA (:8001)
curl -X POST http://127.0.0.1:8001/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email":"<tu_master>@alia.local","password":"<tu_password>"}'

# Vía PQRS (:8002)
curl -X POST http://127.0.0.1:8002/api/auth/login \
  -H "Content-Type: application/json" \
  -d '{"username":"<tu_master>","password":"<tu_password>"}'
```

### B. Vincular manualmente otra organización y su `COMPANERO_API_KEY`

1. Da de alta la organización y su usuario `MAESTRO` en ALIA mediante `POST http://127.0.0.1:8001/api/v1/organizations/alta-maestro` (o `POST /api/v1/auth/registro-maestro`).
2. Obtén o regenera su clave de organización en `GET /api/v1/organizations/me/api-key` (con el JWT de ALIA).
3. Configura esa misma clave en `COMPANERO_API_KEY` dentro de `.env` y recrea `api-pqrs` (`docker compose up -d api-pqrs`) para que las llamadas a `POST http://api-companero:8000/api/v1/intake/pqr` queden asociadas al `organization_id` correspondiente.

---

## 8. Contrato Exacto del Payload JSON (`PQRS` → `ALIA`)

Cuando se crea una PQRS (`POST /api/v1/pqrs/`), `app/modules/pqrs/services/companero_client.py` envía una petición HTTP `POST /api/v1/intake/pqr` a `http://api-companero:8000` con header `X-API-Key: <COMPANERO_API_KEY>` (en logs locales se redactan `client_name`, `client_email` y cuerpo de texto):

```json
{
  "organization_id": "550e8400-e29b-41d4-a716-446655440000",
  "ticket_type": "CLAIM",
  "priority": "HIGH",
  "department_code": "ATENCION_USUARIO",
  "text": "[MASKED_PERSON] solicita revisión de cobro...",
  "tracking_number": "PQR-2026-00001",
  "external_reference": "PQR-2026-00001",
  "client_name": "Cliente Demo",
  "client_email": "cliente@ejemplo.com",
  "due_date": "2026-11-30T17:00:00+00:00",
  "decision_justification": "Prioridad calculada según impacto..."
}
```

- `PQRCreateRequest` en `app/modules/intake/schemas.py` normaliza automáticamente `organization_id` hacia `id_organizacion` y valida el `X-API-Key` asociado a `organizacion`.
- **Resiliencia**: si `api-companero` está temporalmente caído, `send_pqr_to_companero` retorna `False` sin impedir la creación del ticket ni la escritura en `outbox_events`. Al recuperarse `api-companero`, su worker de polling (`PQRS_POLLING_INTERVAL_SECONDS=10.0`) consume los eventos pendientes vía `GET /api/v1/events/pending` y confirma cada evento con `POST /api/v1/events/{event_id}/ack`.

---

## 9. Autenticación Unificada y Matriz de Roles y Permisos

Ambos módulos mapean los roles de forma equivalente (`MASTER` en PQRS ↔ `MAESTRO` en ALIA):

| Rol Unificado | Equivalente ALIA / PQRS | Capacidades en Módulo PQRS (`:8002`) | Capacidades en Módulo ALIA (`:8001`) |
| :--- | :--- | :--- | :--- |
| **MASTER** | `MAESTRO` (ALIA) / `MASTER` (PQRS) | Acceso total: crear/listar/reasignar todos los tickets, gestionar áreas y funcionarios, consultar métricas globales, alertas SLA, auditoría y consumir `/api/v1/events/*`. | Acceso total de administración en su organización: gestión de usuarios (`SUPERVISOR`, `ANALISTA`), configuración de SLA, gestión de organización/API keys, base de conocimiento RAG, plantillas, supervisión, revisión de borradores y tablero ejecutivo. |
| **SUPERVISOR** | `SUPERVISOR` | Ver todos los tickets y métricas operativas, filtrar por área, reasignar casos y consultar alertas de vencimiento SLA (sin acceso administrativo exclusivo de MASTER en `/api/v1/events/*`). | Supervisar analistas asignados, reasignar/rotar casos, revisar y aprobar borradores generados por IA y gestionar seguimiento SLA dentro de su organización. |
| **ANALISTA** | `ANALISTA` | Ver y atender tickets de su área asignada, consultar detalle y trazabilidad básica de su ámbito (sin permisos administrativos ni `/api/v1/events/*`, devuelve `403`). | Consultar su bandeja de tickets asignados, generar/editar borradores RAG asignados y visualizar trazabilidad autorizada según aislamiento multi-tenant. |

### Controles de Seguridad Verificados

1. **JWT con expiración (`exp`) y `JWT_SECRET_KEY` >= 32 caracteres** compartido entre `api-companero` y `api-pqrs`.
2. **Refresh tokens con rotación y detección de reuso**: en PQRS (`refresh_tokens.used`) y ALIA (`auth_session.refresh_jti` con revocación automática de toda la sesión si se detecta reuso).
3. **Blacklist de access tokens al hacer logout**: `token_blacklist` (`pqrs_db`) y `revoked_access_tokens` + `auth_session.revoked_at` (`pqr_asistente`). Los tokens de tipo `refresh` son rechazados en endpoints Bearer.
4. **Rate limiting en login**: máximo **5 intentos fallidos cada 5 minutos** (`HTTP 429`), registrado en `login_attempts` en ambas bases de datos.
5. **Sanitización PII con Presidio**: detección y enmascaramiento de nombres, cédulas/documentos, emails y teléfonos antes de enviar al LLM, guardar en `ai_audits` o enviar a ALIA (`_redact_payload_for_log` también oculta PII en logs).
6. **Hashing seguro con bcrypt**: contraseñas almacenadas mediante `bcrypt`/`bcrypt_sha256`, sin usuarios ni credenciales hardcodeadas.
7. **CORS explícito sin comodín `"*"`**: orígenes restringidos mediante `CORS_ORIGINS` en ambos servicios (`http://127.0.0.1:5173`, `localhost:5173`, `:3000`, `:8001`, `:8002`).
8. **HTTPS en producción**: desplegar detrás de un proxy inverso TLS (Nginx, Caddy o Traefik) exponiendo puertos HTTPS (`443`) y manteniendo comunicación interna HTTP únicamente dentro de `pqrs-shared-network`.

---

## 10. Guía de Troubleshooting

- **`docker compose up` falla por variables faltantes**: revisa `.env` en la raíz usando `docker-compose.env.example` como plantilla (`POSTGRES_USER`, `POSTGRES_PASSWORD`, `PGADMIN_*`, `OPENAI_API_KEY`, `JWT_SECRET_KEY` >= 32 caracteres).
- **Error `401` o clave inválida en `/api/v1/intake/pqr`**: ejecuta `python scripts/create_master.py` o confirma que `COMPANERO_API_KEY` coincide con `organizacion.api_key` de `Organización Demo` (`550e8400-e29b-41d4-a716-446655440000`) en `pqr_asistente`.
- **Login devuelve `429`**: espera 5 minutos tras superar 5 intentos fallidos consecutivos sobre el mismo identificador.
- **Un módulo rechaza el JWT emitido por el otro**: valida que `JWT_SECRET_KEY` y `JWT_ALGORITHM=HS256` sean idénticos en ambos servicios y que las migraciones (`001..020` en ALIA y `alembic upgrade head` en PQRS) estén aplicadas.
- **Errores de CORS en frontend (`:5173`)**: verifica que el origen exacto (`http://127.0.0.1:5173` o `http://localhost:5173`) aparezca en `CORS_ORIGINS` y `frontend/.env` defina `VITE_API_URL=http://127.0.0.1:8001/api/v1`.
- **Eventos en `outbox_events` siguen en `processed = false`**: inspecciona `docker compose logs api-companero` para validar conexión con `PQRS_API_BASE_URL=http://api-pqrs:8000` y `PQRS_POLLING_ENABLED=true`.


