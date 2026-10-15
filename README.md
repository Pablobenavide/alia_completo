# agenete_resolucion_pqr

Agente de IA enfocado en la solución de PQRs (peticiones, quejas, reclamos y sugerencias) a nivel empresarial.

Este proyecto busca automatizar y mejorar la gestión de PQRs mediante inteligencia artificial, optimizando la clasificación, priorización, respuesta y seguimiento de cada caso.

## Descripción

La solución está diseñada para ayudar a las organizaciones a:

- Registrar y gestionar PQRs de forma centralizada
- Clasificar automáticamente cada caso por tipo y gravedad
- Priorizar reclamos y casos de alto impacto
- Recomendar respuestas y acciones de atención
- Detectar patrones recurrentes y tendencias
- Mejorar la trazabilidad del proceso de resolución

## Objetivos

- Reducir tiempos de respuesta frente a solicitudes de clientes o usuarios
- Estandarizar la atención a PQRs con apoyo de IA
- Facilitar la toma de decisiones con análisis inteligente
- Mejorar la experiencia del usuario y la reputación institucional

## Funcionalidades principales

- Registro y seguimiento de casos
- Clasificación automática de PQRs
- Priorización según urgencia y riesgo
- Sugerencias de respuesta apoyadas por IA
- Visualización del estado de cada caso
- Historial de atención y trazabilidad
- Reportes y análisis de tendencias
- Cumplimiento de SLA y tiempos de resolución
- Control de acceso multi-organización
- Base de conocimiento normalizada con ChromaDB

## Tecnologías

El repositorio presenta una base desarrollada principalmente con:

- HTML
- CSS
- JavaScript
- React + Vite (en la parte frontend)
- PostgreSQL
- ChromaDB
- Python
- FastAPI
- Docker

## Estructura del proyecto

```text
agenete_resolucion_pqr/
├── backend/               # API y servicios del backend
│   ├── app/
│   │   ├── api/           # Endpoints de la API
│   │   ├── modules/       # Módulos funcionales (rag, seguridad, etc.)
│   │   ├── models/        # Modelos de datos
│   │   ├── db/            # Conexiones a BD
│   │   ├── core/          # Configuración y seguridad
│   │   └── main.py        # Punto de entrada
│   ├── requirements.txt
│   ├── Dockerfile
│   └── ...
├── frontend/              # Aplicación React + Vite
│   ├── src/
│   ├── public/
│   ├── package.json
│   └── ...
├── docs/                  # Diagramas y documentación
├── docker-compose.yml     # Orquestación de servicios
├── README.md              # Documentación principal
└── ...
```

## Requisitos

- Node.js 18 o superior
- Python 3.11+
- npm o pnpm
- Docker y Docker Compose
- Git

## Instalación

1. Clona el repositorio:

```bash
git clone https://github.com/Pablobenavide/agenete_resolucion_pqr.git
cd agenete_resolucion_pqr
```

2. Instala las dependencias del backend:

```bash
cd backend
pip install -r requirements.txt
```

3. Copia `docker-compose.env.example` a `.env` en la raíz y configura
   contraseñas aleatorias, diferentes y no vacías para PostgreSQL y pgAdmin.
   Usa los mismos valores de PostgreSQL que configuraste en `backend/.env`:

```bash
cp docker-compose.env.example .env
docker-compose up -d
```

Los puertos publicados de PostgreSQL, pgAdmin y Chroma están limitados a
`127.0.0.1`; no los expongas directamente a redes no confiables. La API exige
un token Bearer de un usuario activo, limita las consultas a su organización y
reserva la modificación de documentos y plantillas al rol `MAESTRO`.

4. En otra terminal, instala y ejecuta el frontend:

```bash
cd frontend
npm install
npm run dev
```

## Uso

La aplicación permite gestionar PQRs desde un flujo sencillo:

1. Registrar una nueva solicitud
2. Revisar la clasificación sugerida por el sistema
3. Asignar prioridad o responsable
4. Generar una respuesta o acción recomendada
5. Dar seguimiento hasta cierre del caso

## Autenticación y permisos

El backend expone `POST /api/v1/auth/login`, `POST /api/v1/auth/refresh`,
`POST /api/v1/auth/logout` y `GET /api/v1/auth/me`. El inicio de sesión entrega
tokens de acceso y renovación; el frontend los renueva al recibir un `401` y
revoca la sesión al cerrar sesión. Las contraseñas se verifican con bcrypt
(hash `bcrypt_sha256`, compatible con hashes bcrypt existentes).

Antes de iniciar la API, aplica las migraciones en orden de nombre (`001_init.sql`,
`002_init.sql`, `003_auth_sessions.sql`, `004_password_reset_history.sql`,
`005_plantillas_respuesta.sql`, `006_durable_events.sql`,
`007_external_business_data.sql` y `008_response_revision_history.sql`) a PostgreSQL.
Las migraciones `006` a `008` persisten los eventos pendientes, el esquema de
integración empresarial y el historial de respuestas revisadas.
Configura `JWT_SECRET_KEY` con un secreto aleatorio fuerte y define
`JWT_ALGORITHM`, `JWT_EXPIRATION_MINUTES` y `JWT_REFRESH_EXPIRATION_DAYS` en
`backend/.env`; no uses los valores vacíos de `.env.example` en producción.
Los usuarios deben existir en `usuario_sistema` y tener la contraseña guardada
como hash, nunca como texto plano.

Todos los endpoints funcionales incluidos requieren un token vigente. El rol y
la organización se vuelven a contrastar con el usuario activo en cada petición;
los endpoints con organización en ruta o cuerpo comparan ese valor con el token.
Ningún rol, incluido MAESTRO, puede operar sobre otra organización. La matriz
de permisos está centralizada en
[`backend/app/modules/seguridad/permissions.py`](backend/app/modules/seguridad/permissions.py).
Para iniciar el backend en desarrollo usa el puerto `8001` (el puerto `8000`
está reservado para ChromaDB en Docker); el frontend toma la URL desde
`VITE_API_URL` en `frontend/.env`.

## Arquitectura

El backend sigue una arquitectura de **monolito modular orientado a eventos**:
los módulos de dominio se despliegan como una sola aplicación FastAPI, pero son
propietarios de sus reglas y contratos. No se introducen microservicios ni una
cadena de capas genéricas entre la API y el dominio.

- **Módulo de Seguridad**: autenticación y autorización multi-rol
- **Módulo de Organizaciones**: aislamiento de datos por tenant
- **Módulo de Recepción**: validación e ingesta de PQRs
- **Motor RAG**: procesamiento con IA y recuperación de contexto
- **Módulo de Cumplimiento**: detección de datos sensibles
- **Módulo de Asignación**: distribución automática de casos
- **Gestor de Persistencia**: borradores, métricas y trazabilidad
- **Datos empresariales simulados**: consulta de cuentas, compras y casos en una base SQL
- **Módulo de Reportes**: análisis y métricas

La recepción confirma el registro original y el evento de trabajo en una
transacción PostgreSQL (outbox). Los workers asíncronos procesan sanitización,
recuperación normativa/vectorial y empresarial, generación JSON con el LLM,
ensamblado de plantilla, asignación y persistencia. Los fallos se reintentan y
los que agotan intentos quedan en estado `FAILED`; el endpoint de estado los
expone como `ERROR_PROCESAMIENTO`. El número de workers se controla con
`EVENT_WORKER_CONCURRENCY`, sin añadir Redis ni un servicio operativo extra.
`LLM_TIMEOUT_SECONDS` limita una llamada atascada antes de aplicar el reintento.

La simulación empresarial consiste únicamente en una base de datos PostgreSQL
conectada por SQL; no integra ni se conecta a AS400, CRM u otro sistema fuente.
Sus tablas se crean en el esquema `external_system`. De forma predeterminada
usan la misma instancia PostgreSQL del backend; `EXTERNAL_DATA_DATABASE_URL`
permite apuntar a otra base SQL. Si se configura una base aparte, se aplica
allí `007_external_business_data.sql`. El esquema ofrece `customer_profile`,
`account`, `purchase` y `service_case` para cargar datos simulados. Se enlazan
casos por radicado y registros por `external_reference`, siempre junto con
`id_organizacion`.

El analista guarda ediciones en `response_draft.edited_text`; cada edición y
aprobación crea una versión inmutable en `response_revision`, y la aprobación
registra el usuario responsable tanto en la revisión como en `reviewed_by_user`
y `audit_log`. La trazabilidad se consulta en
`GET /api/v1/recepcion/pqr/{tracking_number}/historial`, respetando la
organización y la asignación del analista.

Consulta `docs/docs/Arquitectura_de_Componentes.md` para el flujo y operación
detallados.

## Estado del proyecto

Proyecto en desarrollo activo, con foco en la definición y validación del flujo de atención a PQRs con apoyo de IA, seguridad multi-organización y cumplimiento de SLA.

## Asignación de analistas a supervisores

Aplicar `backend/app/db/migrations/003_supervisor_assignment.sql` después de
`001_init.sql` y `002_init.sql`. La migración limita las asignaciones a
supervisores activos de la misma organización y crea el historial de cambios.

Los endpoints de usuarios requieren un token Bearer válido. Un usuario maestro
puede consultar analistas y supervisores de su organización, cambiar o quitar
la asignación con `PUT /api/v1/usuarios/{id_analista}/supervisor` enviando
`{"id_supervisor": "<UUID>"}` o `{"id_supervisor": null}`, y consultar el
historial en `GET /api/v1/usuarios/{id_analista}/historial-asignacion`.
Un supervisor consulta únicamente sus analistas asignados mediante
`GET /api/v1/usuarios/mi-equipo`.
