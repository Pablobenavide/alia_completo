# agenete_resolucion_pqr

Agente de IA enfocado en la resolución de PQRs (peticiones, quejas, reclamos y sugerencias) a nivel empresarial.

## Historia de usuario actual: HU-04

### HU-04: Resolución asistida de PQR por analista

Como analista de atención al cliente, quiero recibir una PQR validada, clasificada y priorizada por el sistema, revisar el borrador sugerido por IA, ajustar la respuesta y registrar su cierre con trazabilidad, para resolver cada caso de forma ágil, consistente y alineada con los tiempos de servicio.

### Criterios de aceptación

- El sistema debe recibir una PQR desde un flujo externo o interno y validarla con el identificador de la organización.
- La solicitud debe clasificarse por tipo, prioridad y posible riesgo antes de ser atendida.
- El analista debe visualizar la PQR con contexto relevante, historial y recomendación de respuesta generada por IA.
- El sistema debe permitir revisar, editar y aprobar el borrador de respuesta antes de enviarlo al cliente.
- La asignación del analista debe respetar la organización, la rotación y la configuración de SLA.
- Cada acción debe quedar registrada para trazabilidad y auditoría.
- El supervisor debe poder supervisar cumplimiento de tiempos, estado y métricas del proceso.

## Descripción del producto

La solución está diseñada para ayudar a organizaciones a gestionar PQRs de forma centralizada, inteligente y automatizada. A partir de datos de entrada, la plataforma identifica la naturaleza del caso, recupera contexto normativo, genera un borrador de respuesta con IA y apoya al analista en la revisión final, reduciendo tiempos de atención y mejorando la calidad de la atención.

## Objetivos de la HU-04

- Reducir el tiempo de respuesta frente a PQRs de clientes y usuarios.
- Estandarizar los procesos de revisión y resolución con apoyo de IA.
- Mejorar la trazabilidad y la calidad de las respuestas finales.
- Garantizar el cumplimiento de SLA y prioridad por criticidad.
- Dar visibilidad al supervisor y al usuario maestro sobre el desempeño del proceso.

## Funcionalidades principales

- Recepción y validación de PQRs por organización.
- Clasificación automática por tipo, urgencia y riesgo.
- Recuperación de contexto desde base de conocimiento y normativa.
- Generación de borrador de respuesta con soporte de IA.
- Revisión y edición del texto por parte del analista.
- Asignación automática o manual del caso según reglas de negocio.
- Control de SLA y tiempos de resolución.
- Seguimiento del estado del caso hasta cierre.
- Dashboard de métricas y reportes por organización, analista y supervisor.
- Registro histórico de auditoría y trazabilidad.

## Roles del sistema

- Usuario Maestro: administra la organización, usuarios y configuración institucional.
- Usuario Supervisor: supervisa desempeño, KPI, asignaciones y cumplimiento de SLA.
- Usuario Analista: revisa y resuelve PQRs con apoyo del asistente IA.
- Sistema Origen: ingresa casos desde fuentes externas o internas.

## Arquitectura y flujo

El sistema está compuesto por una capa de frontend para la interacción del usuario, un backend con APIs y lógica de negocio y servicios para almacenamiento, RAG y cumplimiento.

Flujo principal de la HU-04:

1. Se recibe la PQR y se valida la organización.
2. El sistema identifica el tipo de caso, la prioridad y la información sensible.
3. Se recupera contexto relevante desde la base de conocimiento.
4. El motor RAG genera un borrador de respuesta apoyado por IA.
5. El analista revisa el borrador, ajusta el texto y aprueba la respuesta.
6. Se registra la resolución y se actualiza el estado del caso.
7. El supervisor monitorea cumplimiento, tiempos y métricas.

## Tecnologías

El repositorio integra una solución full-stack con enfoque en IA y gestión operativa:

- Frontend: React + Vite
- Backend: Python + FastAPI
- Base de datos: PostgreSQL
- Búsqueda y recuperación semántica: ChromaDB
- Inteligencia artificial: integraciones de LLM para redacción y soporte de respuesta
- Contenedores: Docker
- Infraestructura y despliegue: Docker Compose

## Estructura del repositorio

```text
agenete_resolucion_pqr/
├── backend/                 # API y servicios del backend
│   ├── app/
│   ├── requirements.txt
│   └── Dockerfile
├── frontend/                # Aplicación web del usuario
├── docs/                    # Diagramas y documentación de arquitectura
├── docker-compose.yml       # Orquestación de servicios
├── README.md                # Documentación principal
├── .gitignore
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

2. Configura y levanta los servicios del backend:

```bash
cd backend
pip install -r requirements.txt
```

3. Levanta la infraestructura con Docker Compose:

```bash
docker-compose up --build
```

4. Ejecuta el frontend:

```bash
cd frontend
npm install
npm run dev
```

## Uso recomendado

La experiencia de uso principal del producto es la siguiente:

1. Iniciar sesión con un rol asignado.
2. Consultar la bandeja de PQRs.
3. Revisar la prioridad, clasificación y sugerencia de respuesta.
4. Aprobar o ajustar la respuesta generada por IA.
5. Registrar el cierre o la escalación del caso.
6. Monitorear SLA y métricas desde el panel de supervisor.

## Estado del proyecto

Proyecto en desarrollo con un enfoque funcional centrado en la resolución asistida de PQRs, la trazabilidad operativa y la automatización de respuestas con IA.

## Alcance de la última historia de usuario

La última historia de usuario implementada, HU-04, prioriza la experiencia del analista y la gobernanza del proceso de atención a PQRs. Su objetivo principal es asegurar que cada caso se atienda con información contextual, respuesta asistida por IA, validación humana y cumplimiento de tiempos de servicio.

