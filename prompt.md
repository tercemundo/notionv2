Actúa como un Staff Product Engineer + Software Architect + Tech Lead de una startup SaaS.

Quiero que me hagas un documento EXTREMADAMENTE DETALLADO, funcional y técnico, para diseñar y construir un clon de Notion, orientado a producción. No quiero una respuesta genérica: necesito una especificación integral de producto, arquitectura, datos, backend, frontend, colaboración en tiempo real, permisos, escalabilidad, observabilidad, seguridad y roadmap.

### Objetivo
Describí TODO lo necesario para construir un clon de Notion moderno que incluya, como mínimo:
- Documentos basados en bloques.
- Editor estilo Notion con slash commands.
- Páginas anidadas.
- Bases de datos tipo Notion.
- Diferentes vistas de base de datos: table, board/kanban, calendar, timeline y gallery.
- Propiedades por tipo.
- Relaciones y rollups entre bases.
- Comentarios.
- Presencia/collaboration en tiempo real.
- Historial/versionado.
- Búsqueda global.
- Sidebar con árbol de navegación.
- Compartir páginas por link y permisos por usuario/espacio.
- Workspaces/teamspaces.
- Import/export.
- API pública.
- Integraciones.
- Automatizaciones básicas.
- Aplicación web responsive.

### Contexto de entrega
Quiero que estructures la respuesta como si fuera el documento base para arrancar un proyecto real con un equipo de ingeniería. Debe servir para:
1. definir alcance,
2. elegir stack,
3. diseñar arquitectura,
4. modelar datos,
5. planificar iteraciones,
6. estimar complejidad y riesgos.

### Formato obligatorio de salida
Organizá la respuesta en estas secciones exactas y en este orden:

1. Resumen ejecutivo
2. Supuestos de producto
3. Benchmark conceptual de funcionalidades tipo Notion
4. Alcance MVP vs V1 vs V2
5. Requerimientos funcionales
6. Requerimientos no funcionales
7. Casos de uso y user journeys
8. Modelo de dominio
9. Diseño del editor por bloques
10. Diseño de bases de datos tipo Notion
11. Diseño de colaboración en tiempo real
12. Modelo de permisos y sharing
13. Arquitectura frontend
14. Arquitectura backend
15. Diseño de storage y persistencia
16. Diseño de búsqueda e indexación
17. Diseño de notificaciones y automatizaciones
18. API pública e integraciones
19. Seguridad y compliance
20. Observabilidad y operación
21. Escalabilidad y performance
22. Estrategia de testing y QA
23. Roadmap por fases
24. Riesgos técnicos y trade-offs
25. Propuesta concreta de stack tecnológico
26. Estructura de equipos
27. Estimación de complejidad por módulo
28. Backlog inicial de épicas e historias
29. Esquema de base de datos inicial
30. Endpoints/contratos iniciales
31. Eventos en tiempo real y colas
32. Conclusión técnica final

### Nivel de detalle esperado
En cada sección necesitás profundizar de verdad. Quiero análisis técnico, no marketing. Cuando corresponda:
- usá tablas comparativas,
- diagramas ASCII,
- listas jerárquicas,
- flujos paso a paso,
- pseudocódigo,
- esquemas de entidades,
- ejemplos de payloads JSON,
- propuestas de endpoints REST o GraphQL,
- eventos WebSocket,
- ejemplos de CRDT u Operational Transform si aplica,
- particionamiento de responsabilidades por servicio.

---

## 1) Resumen ejecutivo
Explicá en 10-20 puntos:
- qué partes hacen que clonar Notion sea difícil,
- qué se puede simplificar al inicio,
- cuáles son los principales drivers de arquitectura.

## 2) Supuestos de producto
Definí supuestos explícitos, por ejemplo:
- single-tenant vs multi-tenant,
- B2B SaaS,
- web first,
- mobile después,
- workspaces colaborativos,
- permisos jerárquicos,
- editor block-based,
- near real-time collaboration.

Si asumís algo, decilo explícitamente.

## 3) Benchmark conceptual de funcionalidades tipo Notion
Quiero que enumeres y clasifiques las capacidades núcleo de un producto tipo Notion, por dominios:
- Docs
- Wikis
- Databases
- Project management views
- Collaboration
- Search
- AI/automation
- Sharing
- Enterprise/admin
- API/platform

Para cada dominio:
- objetivo de negocio,
- funcionalidad mínima,
- funcionalidad avanzada,
- complejidad técnica,
- dependencias arquitectónicas.

## 4) Alcance MVP vs V1 vs V2
Armá una tabla muy concreta con columnas:
- Módulo
- MVP
- V1
- V2
- Motivo de priorización
- Riesgo técnico

Quiero que seas estricto y que digas qué dejarías afuera en MVP.

## 5) Requerimientos funcionales
Describí en detalle requerimientos funcionales por módulo:
- autenticación,
- onboarding,
- workspaces,
- teamspaces,
- páginas,
- editor,
- bloques,
- bases de datos,
- propiedades,
- filtros,
- vistas,
- comments,
- mentions,
- backlinks,
- templates,
- file uploads,
- sharing,
- search,
- notifications,
- audit trail,
- admin settings,
- imports/exports.

Para cada uno:
- descripción,
- actores,
- precondiciones,
- flujo principal,
- edge cases,
- reglas de negocio.

## 6) Requerimientos no funcionales
Detallá:
- latencia objetivo,
- throughput esperado,
- consistencia,
- disponibilidad,
- RPO/RTO,
- multi-region si aplica,
- seguridad,
- privacidad,
- extensibilidad,
- costo operativo,
- mantenibilidad,
- observabilidad.

Separá lo “necesario en MVP” de lo “necesario en escala”.

## 7) Casos de uso y user journeys
Definí journeys completos para:
- crear workspace,
- crear página,
- editar con bloques,
- invitar usuarios,
- compartir documento,
- crear base de datos,
- relacionar dos databases,
- comentar una página,
- ver historial,
- restaurar versión,
- usar búsqueda global,
- mover páginas en el árbol,
- duplicar templates.

Quiero flujos felices + edge cases + fallos recuperables.

## 8) Modelo de dominio
Diseñá el dominio principal. Identificá entidades, aggregates, bounded contexts y relaciones.
Quiero al menos:
- User
- Workspace
- Teamspace
- Membership
- Page
- Block
- Document
- Database
- DatabaseView
- PropertyDefinition
- PropertyValue
- Relation
- Comment
- Mention
- PermissionGrant
- ShareLink
- FileAsset
- ActivityEvent
- Revision
- Template
- Automation
- Integration

Para cada entidad:
- propósito,
- atributos principales,
- invariantes,
- relaciones.

Incluí un diagrama ASCII del dominio.

## 9) Diseño del editor por bloques
Necesito que expliques a fondo cómo diseñar el editor.
Cubrir:
- representación interna de bloques,
- árbol o lista con parent/position,
- tipos de bloque,
- nested blocks,
- headings,
- toggle lists,
- callouts,
- quotes,
- code blocks,
- embeds,
- synced blocks si los considerás,
- tablas simples,
- page mentions,
- inline formatting,
- slash commands,
- selección de bloques,
- drag and drop,
- copy/paste,
- undo/redo,
- shortcuts.

Quiero que propongas:
- modelo de datos,
- modelo de rendering,
- operaciones del editor,
- estrategia de persistencia,
- estrategia de reordenamiento,
- cómo resolver positions/gaps,
- cómo representar rich text annotations.

Compará alternativas:
- Slate
- ProseMirror / TipTap
- Lexical
- editor propio

Y recomendá una opción con justificación técnica.

## 10) Diseño de bases de datos tipo Notion
Explicá cómo modelar databases tipo Notion.
Necesito:
- database as first-class object,
- rows/pages híbridas,
- schema dinámico,
- propiedades tipadas,
- select/multi-select,
- text,
- number,
- checkbox,
- date,
- people,
- relation,
- rollup,
- formula,
- files,
- url,
- email,
- phone,
- status.

Detallá:
- cómo guardar schema,
- cómo guardar values,
- validaciones,
- indexing,
- filtros complejos,
- sorting,
- grouping,
- computed properties,
- vistas materializadas si aplican.

Compará enfoques:
- PostgreSQL JSONB
- EAV
- tablas por tipo
- híbrido relacional + JSONB

Recomendá uno y justificá trade-offs.

## 11) Diseño de colaboración en tiempo real
Esta sección tiene que ser profunda.
Quiero que cubras:
- presencia,
- cursores,
- indicadores de typing,
- edición colaborativa,
- sincronización de cambios,
- conflictos,
- offline editing,
- merge,
- reconexión,
- ordering de eventos,
- snapshots,
- compaction.

Compará:
- Operational Transform
- CRDT
- locking optimista
- last-write-wins

Para cada opción:
- ventajas,
- desventajas,
- complejidad,
- impacto en producto.

Después recomendá una arquitectura concreta para MVP y para escala.
Incluí:
- WebSocket event model,
- persistence pipeline,
- state sync,
- document room management.

## 12) Modelo de permisos y sharing
Definí un modelo completo de autorización:
- permisos por workspace,
- teamspace,
- página,
- database,
- vista,
- comentario,
- link sharing,
- invitados externos,
- herencia,
- overrides,
- ownership,
- roles admin/member/guest,
- permisos de lectura/escritura/comentario/share/admin.

Quiero:
- matriz de permisos,
- reglas de herencia,
- precedencia de reglas,
- ejemplos conflictivos,
- estrategia de evaluación eficiente.

## 13) Arquitectura frontend
Definí una arquitectura frontend de nivel producción.
Cubrir:
- framework recomendado,
- manejo de estado,
- server state vs client state,
- routing,
- editor state,
- optimistic updates,
- offline cache,
- virtualización,
- performance,
- design system,
- accesibilidad,
- file uploads,
- error boundaries.

Proponé estructura de carpetas y módulos.

## 14) Arquitectura backend
Quiero una arquitectura backend clara.
Compará:
- monolito modular,
- modular monolith,
- microservices,
- event-driven.

Proponé una opción concreta para una startup early-stage.
Detallá:
- módulos,
- responsabilidades,
- APIs,
- jobs async,
- workers,
- realtime gateway,
- search indexing pipeline,
- notifications pipeline.

Incluí diagrama ASCII de arquitectura.

## 15) Diseño de storage y persistencia
Explicá cómo almacenar:
- metadata relacional,
- contenido de documentos,
- blobs/archivos,
- revisiones,
- activity logs,
- permission grants,
- snapshots colaborativos,
- índices de búsqueda.

Quiero partición entre:
- OLTP,
- object storage,
- cache,
- search engine,
- event stream.

## 16) Diseño de búsqueda e indexación
Detallá búsqueda global estilo workspace.
Cubrir:
- indexación de páginas,
- contenido de bloques,
- títulos,
- backlinks,
- comentarios,
- tags,
- ranking,
- ACL-aware search,
- incremental indexing,
- reindex,
- highlighting,
- typo tolerance,
- filters.

Compará PostgreSQL full-text vs OpenSearch/Elasticsearch vs Meilisearch.

## 17) Diseño de notificaciones y automatizaciones
Explicá:
- menciones,
- comentarios,
- shares,
- cambios importantes,
- recordatorios,
- triggers de database,
- automations básicas,
- colas,
- retries,
- deduplicación.

## 18) API pública e integraciones
Quiero que definas:
- objetivos de la API,
- límites,
- versionado,
- auth,
- rate limiting,
- webhooks,
- SDKs,
- integración con Slack, GitHub, Jira, Google Drive u otras.

Incluí ejemplos de endpoints y payloads.

## 19) Seguridad y compliance
Detallá:
- authN/authZ,
- sesiones,
- SSO/SAML futuro,
- SCIM futuro,
- cifrado en tránsito y en reposo,
- auditoría,
- data isolation,
- protección contra abuso,
- file scanning,
- secretos,
- hardening,
- GDPR considerations,
- logs sensibles.

## 20) Observabilidad y operación
Definí:
- logs,
- métricas,
- traces,
- dashboards,
- alertas,
- SLOs,
- runbooks,
- feature flags,
- migration strategy,
- backup/restore,
- disaster recovery.

## 21) Escalabilidad y performance
Explicá cuellos de botella y mitigaciones para:
- documentos grandes,
- pages con miles de bloques,
- databases con muchas filas,
- filtros complejos,
- alta concurrencia de edición,
- search indexing masivo,
- carga de sidebar/tree.

Quiero técnicas concretas:
- pagination,
- cursor-based loading,
- virtualization,
- caching,
- batching,
- denormalization,
- background precompute.

## 22) Estrategia de testing y QA
Quiero estrategia completa:
- unit tests,
- integration tests,
- contract tests,
- e2e,
- editor-specific tests,
- realtime tests,
- migration tests,
- permission tests,
- load tests,
- chaos/failure tests.

## 23) Roadmap por fases
Diseñá un roadmap:
- Fase 0: foundations
- Fase 1: MVP
- Fase 2: collaboration hardening
- Fase 3: databases avanzadas
- Fase 4: enterprise/platform
- Fase 5: AI/automation

Para cada fase:
- objetivos,
- entregables,
- dependencias,
- criterios de salida.

## 24) Riesgos técnicos y trade-offs
Quiero una tabla de riesgos con:
- Riesgo
- Impacto
- Probabilidad
- Señal temprana
- Mitigación
- Plan B

## 25) Propuesta concreta de stack tecnológico
Recomendá un stack completo y justificalo, por ejemplo:
- Frontend
- Backend
- Realtime
- DB
- Cache
- Search
- Queue
- Blob storage
- Auth
- Observability
- Infra
- CI/CD

No te quedes en nombres: explicá por qué.

## 26) Estructura de equipos
Definí qué perfiles hacen falta para construir esto:
- product,
- design,
- frontend,
- backend,
- infra/platform,
- QA,
- data,
- security.
Proponé estructura mínima y estructura ideal.

## 27) Estimación de complejidad por módulo
Asigná a cada módulo:
- complejidad (baja/media/alta/muy alta),
- incertidumbre,
- dependencia externa,
- esfuerzo relativo,
- criticidad arquitectónica.

## 28) Backlog inicial de épicas e historias
Generá un backlog inicial bien armado:
- épicas,
- historias,
- criterios de aceptación,
- dependencias.

## 29) Esquema de base de datos inicial
Proponé esquema inicial en SQL o pseudo-SQL para las tablas principales.
Incluí claves, índices y constraints importantes.

## 30) Endpoints/contratos iniciales
Dame ejemplos concretos de:
- auth
- workspaces
- pages
- blocks
- comments
- databases
- views
- search
- share links
- permissions
- files

Quiero request/response de ejemplo.

## 31) Eventos en tiempo real y colas
Diseñá:
- eventos websocket,
- eventos de dominio,
- eventos de indexing,
- eventos de notificación,
- eventos de auditoría,
- retries y DLQ.

## 32) Conclusión técnica final
Cerrá con:
- arquitectura recomendada,
- decisiones que no postergaría,
- simplificaciones válidas para MVP,
- deuda técnica aceptable,
- deuda técnica peligrosa.

---

### Reglas de calidad de respuesta
- No respondas superficialmente.
- No des una explicación “de alto nivel” solamente.
- No omitas decisiones difíciles.
- Cuando haya varias alternativas, comparalas y elegí una.
- Marcá explícitamente qué harías en MVP y qué dejarías para más adelante.
- Sé concreto y opinado.
- Si falta contexto, asumí un escenario razonable para una startup B2B SaaS multi-tenant y aclará los supuestos.
- Preferí decisiones pragmáticas para un equipo pequeño, pero diseñadas para evolucionar.
- Señalá anti-patrones y errores comunes al clonar Notion.

### Extra importante
Quiero que el resultado final esté escrito como un documento técnico accionable, no como una simple lista de ideas.
