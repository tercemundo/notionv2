# TODO — Clon de Notion (arranque de desarrollo)

Documento accionable para iniciar el desarrollo basado en `prompt.md`.
Stack fijado por el usuario:

- **Frontend:** React + MUI + drag & drop + Slate (editor por bloques)
- **Backend:** FastAPI + Pydantic + SQLAlchemy + SQLite + Alembic

> El alcance de este TODO cubre **MVP funcional** (Fase 0 + Fase 1 de `prompt.md`):
> auth, workspaces, páginas anidadas, editor por bloques con slash commands y drag & drop.
> Las fases posteriores (colaboración en tiempo real, databases completas, vistas avanzadas,
> sharing/permisos complejos, search, automatizaciones, API pública) se dejan como backlog.

---

## Leyenda

- `[ ]` pendiente
- `[~]` en progreso
- `[x]` hecho
- `(blk)` bloqueante para pasos siguientes

---

## 0. Setup del monorepo

- [x] Crear estructura de repositorio
  ```
  notion/
    apps/
      web/                  # React + Vite + TS + MUI
      api/                  # FastAPI
    packages/
      shared/               # tipos/contratos compartidos (TS)
    docker-compose.yml
    Dockerfile (en cada app)
    README.md
  ```
- [x] Inicializar `git`, `.gitignore`, `.editorconfig`, `.nvmrc` / `.python-version`
- [x] Configurar `docker-compose` con servicio `api` (Python) y `web` (Node) + volumen SQLite
- [x] Documentar en `README.md` cómo levantar todo con un solo comando (`docker compose up --build`)
- [x] Tooling: ESLint + Prettier (web) · ruff + mypy (api) · pre-commit hooks · CI (GitHub Actions)
- [x] `packages/shared` con tipos TS tieados a los modelos del backend

> Scaffolding completo y validado con `docker compose up` + smoke HTTP. Ver sección 15
> (decisión técnica acotada) en `prompt.md` para coincidir el resto del plan.

---

## 1. Backend — FastAPI foundations

- [x] Crear `apps/api` con `pyproject.toml` (setuptools + pip) y deps:
  - `fastapi`, `uvicorn[standard]`, `pydantic`, `pydantic-settings`
  - `sqlalchemy>=2.0`, `alembic`, `aiosqlite`
  - `passlib[bcrypt]`, `python-jose[cryptography]`, `python-multipart`
  - `pytest`, `pytest-asyncio`, `httpx` (dev)
- [x] Estructurar app en módulos (modular monolith):
  ```
  apps/api/app/
    core/          # config, security, db base, deps
    domains/
      auth/
      users/
      workspaces/
      pages/
      blocks/
    main.py
  ```
- [x] `core/config.py` con `Settings` (Pydantic Settings), env vars:
  `SECRET_KEY`, `DATABASE_URL=sqlite+aiosqlite:///./notion.db`, `ACCESS_TOKEN_EXPIRE_MINUTES`, `CORS_ORIGINS`
- [x] `core/db.py`: `engine`, `AsyncSessionLocal`, `Base` (DeclarativeBase SQLAlchemy 2.0 async)
- [x] `core/security.py`: hash/verify passwords, crear/verificar JWT (HS256)
- [x] `core/deps.py`: `get_db`, `get_current_user` (stub), dependency injection FastAPI
- [x] Middleware CORS configurable desde settings
- [x] Healthcheck `GET /api/health` → `{ status: "ok" }`
- [x] Smoke tests pytest (7/7) + ruff limpio

---

## 2. Backend — Alembic + primer migration

- [x] `alembic init alembic`
- [x] Configurar `alembic.ini` y `alembic/env.py` para usar `DATABASE_URL` de settings
  e importar todos los modelos en `target_metadata` (descomentar al agregar modelos)
- [ ] Crear migration inicial con tablas: `users`, `workspaces`, `memberships`,
  `pages`, `blocks` (ver esquema abajo) — **arranca acá cuando se agreguen modelos**
- [x] Documentar workflow: `alembic upgrade head` / `alembic revision --autogenerate -m "<msg>"`
- [ ] Seed mínimo: endpoint/script para crear usuario demo + workspace demo

### 2.1 Esquema inicial (MVP)

```sql
users(id PK, email UNIQUE, hashed_password, created_at, updated_at)
workspaces(id PK, name, owner_id FK users, created_at)
memberships(id PK, user_id FK, workspace_id FK, role, UNIQUE(user_id, workspace_id))
pages(id PK, workspace_id FK, parent_id FK pages NULL, title, icon, created_at, updated_at)
blocks(id PK, page_id FK, type, content JSON, position, parent_block_id NULL, created_at, updated_at)
```

---

## 3. Backend — Dominio auth + users

- [ ] Modelos SQLAlchemy: `User`
- [ ] Schemas Pydantic: `UserCreate`, `UserRead`, `Token`, `TokenData`
- [ ] Endpoints:
  - `POST /api/auth/register` → crea usuario, devuelve token
  - `POST /api/auth/login` → verifica password, devuelve token
  - `GET /api/me` → usuario actual
- [ ] Tests con `httpx` + SQLite en memoria: register, login, me, duplicado de email
- [ ] Validaciones: email formato, password mínimo 8 chars, email único

---

## 4. Backend — Dominio workspaces

- [ ] Modelos: `Workspace`, `Membership`
- [ ] Schemas: `WorkspaceCreate`, `WorkspaceRead`, `MembershipRead`
- [ ] Endpoints:
  - `POST /api/workspaces` → crea workspace y membership owner del current user
  - `GET /api/workspaces` → lista workspaces del current user
  - `GET /api/workspaces/{id}` → detalle
- [ ] Policy: solo miembros del workspace pueden verlo
- [ ] Tests: creación, listado, acceso denegado a workspace ajeno

---

## 5. Backend — Dominio pages

- [ ] Modelos: `Page` con `parent_id` autoreferencial
- [ ] Schemas: `PageCreate`, `PageUpdate`, `PageRead`, `PageTreeNode`
- [ ] Endpoints:
  - `POST /api/workspaces/{ws_id}/pages` (con `parent_id` opcional)
  - `GET /api/pages/{id}` → página + arbol de bloques
  - `PATCH /api/pages/{id}` → título, icon
  - `DELETE /api/pages/{id}` → borrar (y descendientes por cascade)
  - `GET /api/workspaces/{ws_id}/pages/tree` → árbol jerárquico para sidebar
  - `POST /api/pages/{id}/move` → cambiar `parent_id`
- [ ] Validación: `parent_id` pertenece al mismo workspace, no crea ciclos
- [ ] Tests: crear, anidar, mover, borrar en cascada, ciclo

---

## 6. Backend — Dominio blocks

- [ ] Modelos: `Block` con `page_id`, `parent_block_id` (bloques anidados), `type`, `content (JSON)`, `position`
- [ ] Tipos de bloque MVP: `paragraph`, `heading1-3`, `bullet_list`, `numbered_list`, `todo`, `toggle`, `quote`, `code`, `divider`
- [ ] Reordenamiento con **fractional indexing** (gap entre posiciones) o `REAL` para evitar reindexes masivos
- [ ] Schemas: `BlockCreate`, `BlockUpdate`, `BlockRead`, `BlockMove`
- [ ] Endpoints:
  - `POST /api/pages/{page_id}/blocks`
  - `PATCH /api/blocks/{id}` → contenido/tipo
  - `DELETE /api/blocks/{id}`
  - `POST /api/blocks/{id}/move` → cambia posición y/o parent
  - `GET /api/pages/{page_id}/blocks` → lista ordenada
- [ ] Validación de tipos de bloque y shape de `content` (Pydantic con discriminador por `type`)
- [ ] Tests: CRUD, reordenar, anidar, eliminar en cascada

---

## 7. Frontend — Web foundations

- [x] Crear `apps/web` con Vite + React + TS
- [x] Instalar y configurar:
  - `@mui/material`, `@mui/icons-material`, `@emotion/react`, `@emotion/styled`
  - `@dnd-kit/core`, `@dnd-kit/sortable`, `@dnd-kit/modifiers`, `@dnd-kit/utilities`
  - `slate`, `slate-react`, `slate-history`
  - `react-router-dom`, `@tanstack/react-query`, `zustand`
  - `axios` (apiClient con interceptores)
  - `vitest`, `@testing-library/react`, `@playwright/test`
- [x] Tema MUI custom (paleta, tipografía) — modo claro listo; oscuro pendiente
- [x] Configurar ESLint, Prettier, TS strict
- [x] Layout base: `App` con router + `QueryClientProvider` + `ThemeProvider` + `CssBaseline`
- [x] Api client con base URL `/api` (proxy Vite → :8000) y manejo de token (localStorage)
- [x] Interceptores: adjuntar `Authorization: Bearer <token>`; limpiar token en 401
- [x] Smoke test vitest + build de producción + typecheck verde

---

## 8. Frontend — Auth

- [ ] Páginas: `/login`, `/register` (MUI formularios)
- [ ] Hook `useAuth` (zustand): login, register, logout, `user` actual
- [ ] Proteger rutas privadas (`PrivateRoute`)
- [ ] Redirección: si no logged → `/login`; si logged y ruta pública → `/app`
- [ ] Tests: flujo register+login, acceso a ruta protegida sin sesión

---

## 9. Frontend — Sidebar con árbol de páginas

- [ ] Componente `Sidebar` con MUI `Tree`/`TreeView` casero + dnd-kit
- [ ] Llamada `GET /api/workspaces/{id}/pages/tree`
- [ ] Render recursivo de nodos; expandir/colapsar; crear página desde sidebar
- [ ] Drag & drop de nodos para reparentar (llama `POST /api/pages/{id}/move`)
- [ ] Indicadores visuales de drop target (between/over)
- [ ] Selector de workspace (MUI `Select`)
- [ ] Persistir estado expandido en localStorage
- [ ] Tests: render árbol, expandir/colapsar, reparentar con dnd

---

## 10. Frontend — Editor por bloques (Slate)

- [ ] Componente `PageEditor` recibe `page` y su lista de blocks
- [ ] Sincronizar blocks backend ↔ Slate:
  - mapear `Block` → nodo Slate y viceversa
  - mantener `block_id` en cada nodo Slate (vía custom property)
- [ ] Soporte de tipos: paragraph, heading 1/2/3, bullet/numbered list, todo, toggle, quote, code, divider
- [ ] Custom rendering por tipo (MUI components donde corresponda)
- [ ] Slash commands: popover con lista filtrable al tipear `/`. Al elegir, inserta bloque del tipo
- [ ] Atajos markdown-style: `#` → h1, `- ` → bullet, `[] ` → todo, `> ` → quote, ``` ``` → code
- [ ] In-line formatting: bold/italic/code con `slate-history` para undo/redo
- [ ] Persistencia: debounced (500ms) sobre el bloque modificado → `PATCH /api/blocks/{id}`
  y creación/eliminación de bloques al hacer Enter/Backspace
- [ ] Optimistic updates con React Query; rollback si la llamada falla
- [ ] Tests: shortcuts, slash command, undo/redo, guardado debounced

### 10.1 Drag & drop dentro del editor

- [ ] Hover handle (⋮⋮) a la izquierda de cada bloque (visible en hover)
- [ ] Usar `@dnd-kit/sortable` para reordenar bloques y anidarlos (indenter visual)
- [ ] On drop → recompute de posiciones (fractional indexing) y `POST /api/blocks/{id}/move`
- [ ] Drag multi-bloque (selección) → stretch goal (no bloqueante MVP)

---

## 11. Integración end-to-end flujo feliz

- [ ] Registro → login → crear workspace → crear página → agregar bloques → recargar y ver todo persistido
- [ ] Anidar páginas y mover entre jerarquía con drag & drop
- [ ] Validar que reordenar bloques persiste tras refresh

---

## 12. Testing y CI

- [ ] Backend: `pytest` con coverage ≥ 60% en dominios core (smoke ya cubierto; falta por dominio)
- [ ] Frontend: `vitest` (unitarios) ya smoke ✓ + `playwright` smoke para flujo feliz (config listo, smoke presente)
- [x] GitHub Actions con jobs `lint`, `test-api`, `test-web` (`.github/workflows/ci.yml`)
- [x] Pre-commit hooks: ruff/format (py), eslint+prettier (ts) (`.pre-commit-config.yaml`)
- [x] `docker-compose` reproducible validado end-to-end

---

## 13. Entregable Fase 1 (definición de done)

Cuando TODOS estos están en `[x]:

- [ ] Usuario puede register/login
- [ ] Usuario puede crear workspace y verlo en selector
- [ ] Sidebar muestra árbol de páginas, permite crear/eliminar/mover
- [ ] Editor permite crear bloques, escritura slash command, atajos
- [ ] Drag & drop de bloques reordena y persiste
- [ ] Drag & drop de páginas reparenta y persiste
- [ ] Recarga del browser mantiene estado completo
- [ ] Tests core presentes y CI verde

---

## 14. Backlog siguiente (no MVP) — recordatorio

Solo referencia, no desarrollar ahora:

- Fase 2 — colaboración tiempo real: WebSocket gateway, CRDT/Yjs o operational transform, presencia, cursores
- Fase 3 — databases notion-style: `Database`, `DatabaseView` (table/board/calendar/timeline/gallery),
  `PropertyDefinition` tipado, `PropertyValue`, relations/rollups, filtros complejos
- Comentarios, menciones, backlinks, templates
- Historial/versionado (`Revision`), restore
- Búsqueda global (Meilisearch o Postgres FTS)
- Sharing por link, invitados externos, matriz de permisos completa
- Import/export (markdown, html, csv)
- Notificaciones y automatizaciones (colas, webhooks)
- API pública versionada + integraciones (Slack, GitHub, Jira…)
- Observabilidad (logs/struct, OpenTelemetry), hardening, SSO/SAML fututo
- File uploads (blobs) + scanning
- Accessibility auditable, performance de documentos grandes (virtualización)

---

## 15. Decisiones técnicas acotadas al MVP

| Decisión | Valor | Notas |
|---|---|---|
| Editor | Slate | Bloques custom + slash commands manejables |
| Drag & drop | @dnd-kit | Sidebar árbol + bloques |
| UI | MUI v5 + Emotion | Estilo Notion vía tema custom |
| Server state | @tanstack/react-query | Caching + optimistic |
| Client state | Zustand | Auth + UI efímera |
| Backend | FastAPI (modular monolith) | Domain folders, core compartido |
| ORM | SQLAlchemy 2.0 tipado | Async-ready para将来 |
| DB | SQLite | Cambiar a Postgres en Fase 2 (solo `DATABASE_URL`) |
| Migrations | Alembic | Nunca tocar schema a mano |
| Auth | JWT HS256 | Rotar a refresh tokens en Fase 2 |
| Realtime | Sin websocket en MVP | Se agrega en Fase 2 |

---

## Cómo correr el stack (cuando esté listo)

```bash
# desde la raíz del repo
docker compose up --build
# web: http://localhost:5173
# api: http://localhost:8000/docs
```

Dev local (sin docker):
```bash
# backend
cd apps/api && uvicorn app.main:app --reload --port 8000
# frontend
cd apps/web && pnpm dev
```
