**HU-02: Diseñar la arquitectura de componentes del asistente**

Documento formal de arquitectura: contrato de entrada/salida de cada componente, mecanismo de propagación del identificador de organización, manejo de errores/timeouts entre el Motor RAG y la API del LLM, y validación cruzada contra los diagramas de secuencia por rol.

**1. Mapa de componentes**

Componentes propios del sistema: Módulo de Seguridad, Módulo de Organizaciones, Módulo de Usuarios, Módulo de Recepción, Motor RAG, Módulo de Cumplimiento, Módulo de Asignación, Gestor de Persistencia, Módulo de Alertas, Módulo de Reportes, Módulo de Visualización.

Componentes/actores externos: Sistema Origen, ChromaDB, PostgreSQL, API del LLM, Usuario Maestro, Usuario Supervisor, Usuario Analista.

**2. Contrato de entrada/salida por componente**

**Módulo de Seguridad**

    -Entrada: credenciales (correo, contraseña) en el login; en toda petición protegida, un token de sesión en la cabecera de la petición.

    -Salida: al iniciar sesión, un token que incluye id_user, role y id_organizacion. En cada petición protegida, un contexto de usuario autenticado disponible para el resto de componentes.

    -Depende de: PostgreSQL (tablas SYSTEM_USER, ORGANIZACION).

    -Expone a: todos los demás componentes, mediante un punto único de validación (middleware/dependencia) que ningún endpoint puede saltarse.

    -Punto de fallo: un fallo aquí bloquea el sistema completo — debe ser el componente más simple y más probado de todos.

**Módulo de Organizaciones**

    -Entrada: datos de alta de un nuevo usuario maestro (nombre_organizacion, segmento_industria).

    -Salida: un id_organizacion nuevo, asociado al usuario maestro que lo creó.

    -Depende de: PostgreSQL.

    -Expone a: Módulo de Usuarios para asociar nuevos usuarios a esa organización y Módulo de Seguridad para incluir el id_organizacion en el token de todos los usuarios de esa organización.

**Módulo de Usuarios**

    -Entrada: comandos de administración (crear, deshabilitar, eliminar, cambiar rol, restablecer contraseña) + el contexto de quién los ejecuta (entregado por el Módulo de Seguridad).

    -Salida: confirmación de la operación + un registro en el historial (AUDIT_LOG).

    -Depende de: Módulo de Seguridad para saber el rol y el alcance de quien ejecuta la acción, PostgreSQL.

    -Expone a: Módulo de Visualización (pantallas de gestión de usuarios del maestro y de restablecimiento del supervisor).

    -Regla de alcance: valida siempre que el usuario objetivo pertenezca a la misma organización que quien ejecuta la acción y, si es un supervisor, que el analista esté asignado a él.

**Módulo de Recepción**

    -Entrada: el JSON del Sistema Origen (tracking_number, ticket_type, priority, department_code, due_date, sanitized_text, decision_justification) + una credencial de organización (clave de acceso propia por organización, no un token de usuario).

    -Salida: un objeto de PQR validado, con id_organizacion ya resuelto, y una fila durable en la cola de eventos dentro de la misma transacción que conserva la reclamación original.

    -Depende de: Módulo de Organizaciones (para resolver qué organización corresponde a la credencial recibida).

    -Expone a: Sistema Origen a través del endpoint autenticado de recepción.

    -Punto de fallo: una credencial de organización inválida o ausente debe rechazar la solicitud aquí mismo, antes de gastar recursos en el resto del flujo.

**Motor RAG**

    -Entrada: la PQR anonimizada, su organización y las referencias del sistema empresarial.

    -Salida: el borrador de texto (ia_draft_text) y los datos de consumo (prompt_tokens, completion_tokens, latency_ms, ai_model_version) hacia el Gestor de Persistencia.

    -Depende de: ChromaDB, PostgreSQL del sistema empresarial (recuperación de contexto), Módulo de Cumplimiento (anonimización) y API del LLM.

    -Expone a: Módulo de Recepción (recibe de él) y Gestor de Persistencia (entrega a él).

    -Punto de fallo: los errores se propagan al worker durable y se reintentan; nunca se convierten en un borrador de éxito sin contexto.

**Módulo de Cumplimiento**

    -Entrada: el texto de la solicitud y el contexto normativo recuperado, antes de ensamblar el prompt.

    -Salida: el mismo texto con cualquier dato personal reemplazado por un marcador genérico, o una señal de bloqueo si detecta datos de categoría sensible.

    -Depende de: ningún servicio externo (reglas propias o motor de detección local).

    -Expone a: Motor RAG únicamente.

    -Regla dura: ante cualquier error interno de este módulo, el comportamiento por defecto es bloquear el envío al LLM, nunca dejarlo pasar sin revisar (fail-safe, no fail-open).

**Módulo de Asignación**

    -Entrada: una solicitud de asignación (id_response, id_organizacion) desde el Gestor de Persistencia.

    -Salida: el id_user del analista que corresponde según el turno rotativo.

    -Depende de: PostgreSQL (para consultar los analistas activos de esa organización y su historial de asignaciones).

    -Expone a: Gestor de Persistencia únicamente.

    -Regla dura: la consulta y la escritura de la asignación ocurren en una misma transacción atómica, para que dos borradores generados casi al mismo tiempo nunca terminen asignados al mismo analista por una condición de carrera.

**Gestor de Persistencia**

    -Entrada: eventos desde Módulo de Recepción, Motor RAG y Módulo de Asignación; comandos desde el Módulo de Visualización (enviar respuesta final).

    -Salida: confirmaciones de guardado, registros en AUDIT_LOG, y el disparo de la siguiente asignación automática tras cada aprobación.

    -Depende de: PostgreSQL, Módulo de Asignación.

    -Expone a: módulos de dominio. Cada módulo es propietario de sus escrituras y transacciones; no existe una capa de persistencia central que todo módulo deba atravesar.

**Módulo de Alertas**

    -Entrada: ninguna petición externa — se dispara solo, por una tarea programada diaria.

    -Salida: una notificación al supervisor correspondiente + un evento en AUDIT_LOG.

    -Depende de: PostgreSQL (plazos de las PQR pendientes) y Módulo de Usuarios (para resolver qué supervisor corresponde a cada analista).

    -Expone a: nadie directamente — su efecto se observa en la notificación entregada y en el historial.

    -Punto de fallo: si el proceso programado no corre un día, ninguna alerta de ese día se genera y no hay reintento automático salvo que se implemente uno explícito.

**Módulo de Reportes**

    -Entrada: una solicitud de consulta (qué panel, id_organizacion o id_supervisor, filtros de fecha).

    -Salida: datos agregados — conteos, promedios, porcentajes, tendencias, proyecciones.

    -Depende de: PostgreSQL.

    -Expone a: Módulo de Visualización.

    -Regla dura: nunca agrega datos de más de una organización en una misma respuesta; si la consulta viene de un supervisor, además restringe a los analistas asignados a él.

**Módulo de Visualización (frontend)**

    -Entrada: interacción del usuario + las respuestas de los demás módulos vía API.

    -Salida: peticiones HTTP hacia el backend.

    -Depende de: todos los módulos de backend, siempre a través de la API — nunca accede directamente a PostgreSQL o ChromaDB.

    -Expone a: el usuario final (analista, supervisor o maestro), con vistas distintas según el rol autenticado.

**3. Propagación del identificador de organización**

El id_organizacion es el dato que sostiene todo el aislamiento. Reglas fijas:

    -Nunca es un parámetro que el cliente pueda escribir. No se recibe en el cuerpo de la petición ni en la URL como algo editable por el usuario — siempre se resuelve del lado del servidor.

    -Para usuarios autenticados: el Módulo de Seguridad lo incluye dentro del token al iniciar sesión. Un middleware lo extrae de ese token en cada petición y lo inyecta al contexto de la petición, disponible para cualquier componente que lo necesite.

    -Para la petición del Sistema Origen (sin sesión de usuario): se resuelve a partir de una credencial de organización propia (una clave de acceso por organización), validada por el Módulo de Recepción a través del Módulo de Organizaciones — nunca viene declarado como campo dentro del JSON de la PQR.

    -Regla dura para cualquier consulta: todo componente que consulta o escribe en PostgreSQL o en ChromaDB debe incluir id_organizacion como filtro obligatorio, no opcional. Una consulta sin ese filtro se considera un defecto de seguridad, no un detalle de implementación.

    -Para el Módulo de Asignación: la rotación de analistas nunca cruza organizaciones — se calcula siempre dentro del conjunto de analistas de la misma organización que la PQR.

**4. Manejo de errores y timeouts entre el Motor RAG y la API del LLM**

    -Timeout por invocación: se define un límite fijo (por ejemplo, 15-20 segundos) para la respuesta del LLM.

    -Reintentos con backoff: ante un timeout o error transitorio, se reintenta un número limitado de veces (por ejemplo, 3 intentos), con una espera creciente entre cada uno (ej. 2s, 4s, 8s), para no saturar la API en caso de una caída temporal.

    -Circuito de protección (circuit breaker): si el LLM falla de forma consecutiva más allá de un umbral en un periodo corto, el sistema deja de intentar por un tiempo definido y responde con un error controlado inmediato, en lugar de acumular timeouts repetidos que degraden todo el sistema.

    -Sin PQR huérfanas: si tras agotar los reintentos el LLM sigue sin responder, la PQR no debe quedar sin ningún registro. Se guarda con un estado de "generación pendiente/fallida" para reintento posterior, en vez de perderse — esto es coherente con la regla de negocio de que ninguna PQR puede quedar sin resolución.

    -Registro obligatorio: cada fallo, cada reintento y cada apertura del circuito de protección quedan registrados en el historial, con la marca de tiempo y el motivo.

**5. Puntos de fallo identificados**

    -Punto de fallo: ChromaDB no disponible.

    -Componente afectado: Motor RAG.

    -Efecto si ocurre: No se puede recuperar contexto normativo; sin fallback, la generación no puede continuar de forma confiable.

    -Punto de fallo: API del LLM sin respuesta o con timeout.

    -Componente afectado: Motor RAG.

    -Efecto si ocurre: Cubierto por reintentos + circuito de protección (sección 4).

    -Punto de fallo: PostgreSQL no disponible.

    -Componente afectado: Componentes del sistema dependientes de SQL.

    -Efecto si ocurre: Caída total del sistema.

    -Punto de fallo: Credencial de organización inválida o ausente.

    -Componente afectado: Módulo de Recepción.

    -Efecto si ocurre: La solicitud se rechaza antes de entrar al flujo, evitando procesar datos sin tenant identificado.

    -Punto de fallo: Falla interna del Módulo de Cumplimiento.

    -Componente afectado: Motor RAG.

    -Efecto si ocurre: Debe bloquear el envío al LLM por defecto (fail-safe), nunca dejarlo pasar sin revisar.

    -Punto de fallo: El job de alertas no se ejecuta un día.

    -Componente afectado: Módulo de Alertas.

    -Efecto si ocurre: Las notificaciones de ese día no se generan; no hay reintento automático.

## Arquitectura implementada: monolito modular por eventos

La arquitectura objetivo es un único backend FastAPI desplegable y escalable
por réplicas, dividido por capacidades de negocio (Recepción, Cumplimiento,
RAG, Contexto Empresarial, Asignación, Persistencia, Seguridad y Reportes).
No se usa una arquitectura por capas ni se introducen microservicios. Cada
módulo ejecuta su lógica directamente y publica/consume contratos de dominio;
la API solo valida la entrada y confirma la recepción.

### Flujo y límites síncronos

1. `POST /api/v1/recepcion/pqr` valida el JSON y persiste `original_text`,
   metadatos, auditoría y un evento `PQRReceivedEvent` en la misma transacción
   PostgreSQL. Devuelve `202 Accepted` con el radicado; no espera a Presidio,
   ChromaDB, el sistema SQL externo ni al proveedor LLM.
2. Workers asíncronos reclaman eventos con `FOR UPDATE SKIP LOCKED`, por lo
   que pueden procesar varias PQR en paralelo o ejecutarse en varias réplicas.
   La tabla `event_outbox` hace durable el trabajo frente a reinicios y aplica
   reintentos con espera incremental. Los fallos agotados quedan como `FAILED`
   y se reflejan como `ERROR_PROCESAMIENTO` en la consulta de estado.
3. Cumplimiento anonimiza la PQR original y guarda `sanitized_text`. El RAG
   consulta el índice normativo y el conocimiento vectorial de la organización,
   y además consulta la base SQL simulada para recuperar los datos asociados al
   radicado o a `external_reference`. Todo texto recuperado se vuelve a anonimizar
   antes de incluirlo en el prompt.
4. El LLM debe devolver JSON válido con decisión y campos de respuesta
   explícitos. Una salida ausente o mal formada falla el evento y se reintenta;
   no se crea un borrador con una decisión por defecto. La decisión elige la
   plantilla activa y sus marcadores se ensamblan con la información del LLM y
   las variables del ticket.
5. Persistencia guarda de forma atómica el borrador, métricas, asignación y
   trazabilidad. La visualización consulta `/api/v1/recepcion/bandeja` y el
   estado del radicado. Las ediciones se guardan en
   `response_draft.edited_text` y en `response_revision`; la aprobación guarda
   el texto final y el usuario responsable (`reviewed_by_user` y `audit_log`).
   La línea de tiempo se expone en
   `GET /api/v1/recepcion/pqr/{tracking_number}/historial` con las mismas
   restricciones de organización y asignación.

### Datos empresariales y aislamiento

`007_external_business_data.sql` crea el esquema `external_system` dentro de
una base PostgreSQL, con tablas para perfiles de cliente, cuentas, compras y
casos de ejemplo. Es una base SQL simulada: no conecta con AS400, CRM ni otros
sistemas fuente y no sincroniza datos desde ellos. Las búsquedas reciben
`id_organizacion` desde el usuario autenticado y combinan ese tenant con el
radicado o la referencia de la simulación; nunca hacen una búsqueda global por número
de cliente. `external_reference` es un campo opcional del JSON de recepción
que permite enlazar el ticket con un cliente simulado sin inferir
identificadores desde texto libre.

Para poblar la base SQL simulada, insertar primero el perfil del cliente en
`external_system.customer_profile`, después sus cuentas y compras, y por
último los casos con el mismo `tracking_number` que la PQR. La clave
`customer_reference` debe coincidir con `external_reference` del JSON y
`id_organizacion` debe ser el UUID propietario del caso.

Por defecto, la simulación usa la misma instancia PostgreSQL y esquema lógico
separado, reduciendo el costo operacional. `EXTERNAL_DATA_DATABASE_URL` permite conectarse a una base PostgreSQL aparte;
en ese caso se aplica la migración
`007_external_business_data.sql` a esa base, y `006` y `008` permanecen en la
base transaccional de PQR.

### Operación

- Aplicar en orden las migraciones `001` a `008` antes de arrancar el backend.
- Ajustar `EVENT_WORKER_CONCURRENCY` según los límites del proveedor LLM y la
  capacidad de PostgreSQL; el valor inicial es cuatro.
- `EVENT_WORKER_POLL_INTERVAL_SECONDS` define el sondeo cuando no hay eventos;
  `EVENT_WORKER_MAX_ATTEMPTS` limita reintentos antes de `FAILED`.
- `LLM_TIMEOUT_SECONDS` evita mantener un evento ocupado indefinidamente por
  una llamada del modelo sin respuesta.
- Los eventos agotados se conservan como `FAILED` y se consultan por
  `GET /api/v1/recepcion/pqr/{tracking_number}/estado`. Tras corregir la causa,
  operaciones puede reencolarlos actualizando la fila correspondiente de
  `event_outbox` a `RETRY`, restableciendo `attempts` y `available_at`.
- La API y los workers comparten el mismo proceso para que el despliegue sea
  sencillo. El outbox permite arrancar más réplicas sin perder ni reclamar
  simultáneamente el mismo evento. Si se separan workers en despliegues futuros,
  se ejecuta el mismo backend con un modo worker dedicado.
- `original_text` contiene la reclamación original para su conservación y
  auditoría; únicamente `sanitized_text` y contexto empresarial sanitizado
  llegan al LLM.
