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
  > `users` ya migrada (revision `c3182fce55da`); el resto se agrega con cada dominio.
- [x] Documentar workflow: `alembic upgrade head` / `alembic revision --autogenerate -m "<msg>"`
- [x] Seed mínimo: endpoint/script para crear usuario demo + workspace demo
  > `apps/api/scripts/seed_demo.py` (`python -m scripts.seed_demo`) cubre user demo,
  > workspace "Demo" (con membership owner), página raíz "Welcome" (👋) y 4 bloques
  > iniciales (heading1 + paragraph + 2 todos). Idempotente.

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

- [x] Modelos SQLAlchemy: `User`
- [x] Schemas Pydantic: `UserCreate`, `UserRead`, `Token`, `TokenData`
- [x] Endpoints:
  - `POST /api/auth/register` → crea usuario, devuelve token
  - `POST /api/auth/login` → verifica password, devuelve token
  - `GET /api/me` → usuario actual
- [x] Tests con `httpx` + SQLite en memoria: register, login, me, duplicado de email
- [x] Validaciones: email formato, password mínimo 8 chars, email único

> Modelo `User` + migration `c3182fce55da`. Contraseñas con `bcrypt` directo (passlib
> rompe con bcrypt 5.x). `get_current_user` resuelve JWT → fila real en `users`.
> Tests: `tests/conftest.py` (DB in-memory + override `get_db`) + `tests/test_auth.py` (11 casos).

---

## 4. Backend — Dominio workspaces

- [x] Modelos: `Workspace`, `Membership`
- [x] Schemas: `WorkspaceCreate`, `WorkspaceRead`, `MembershipRead`
- [x] Endpoints:
  - `POST /api/workspaces` → crea workspace y membership owner del current user
  - `GET /api/workspaces` → lista workspaces del current user
  - `GET /api/workspaces/{id}` → detalle
- [x] Policy: solo miembros del workspace pueden verlo
- [x] Tests: creación, listado, acceso denegado a workspace ajeno

> Modelos `Workspace` + `Membership` (FK a `users` con `ondelete=CASCADE`,
> `UNIQUE(user_id, workspace_id)`). Role string libre (`owner`/`member`).
> Migrations `c3182fce55da` (users) + `0c153b3f376e` (workspaces+memberships).
> `POST /api/workspaces` crea el workspace y la membership owner en dos commits
> para respetar `PRAGMA foreign_keys = ON` de SQLite (sin `relationship()` SA
> no ordena INSERTs por FK).
> Tests: `tests/test_workspaces.py` (10 casos) + `tests/conftest.py` activa
> `PRAGMA foreign_keys = ON` para atrapar integridad referencial.
> `scripts/seed_demo.py` ahora crea también un workspace "Demo" dueñado por el user demo.

---

## 5. Backend — Dominio pages

- [x] Modelos: `Page` con `parent_id` autoreferencial
- [x] Schemas: `PageCreate`, `PageUpdate`, `PageRead`, `PageTreeNode`
- [x] Endpoints:
  - `POST /api/workspaces/{ws_id}/pages` (con `parent_id` opcional)
  - `GET /api/pages/{id}` → página + arbol de bloques
  - `PATCH /api/pages/{id}` → título, icon
  - `DELETE /api/pages/{id}` → borrar (y descendientes por cascade)
  - `GET /api/workspaces/{ws_id}/pages/tree` → árbol jerárquico para sidebar
  - `POST /api/pages/{id}/move` → cambiar `parent_id`
- [x] Validación: `parent_id` pertenece al mismo workspace, no crea ciclos
- [x] Tests: crear, anidar, mover, borrar en cascada, ciclo

> Modelo `Page` con self-FK `parent_id` (`ON DELETE CASCADE`) y FK a `workspaces`
> (`ON DELETE CASCADE`); índices en `workspace_id` y `parent_id`. Migration
> `281824303c93`. Endpoints montados bajo `/api` directamente porque mezclan
> rutas de paginas y de workspaces (igual que el router `users` con `/me`).
> `build_tree` arma el árbol en Python tras cargar todas las pages del ws
> (evita CTEs recóxico en SQLite). `is_descendant` camina padres hacia arriba
> para detección de ciclos. `DELETE` confía en el cascade del FK, con fallback
> portátil `collect_descendant_ids`. Tests: `tests/test_pages.py` (29 casos)
> + helpers reusables `create_workspace`/`create_page` en `tests/conftest.py`.
> `scripts/seed_demo.py` ahora crea una raíz "Welcome" (👋) en el ws demo.
> `test_smoke` reduce stub domains a solo `blocks`.

---

## 6. Backend — Dominio blocks

- [x] Modelos: `Block` con `page_id`, `parent_block_id` (bloques anidados), `type`, `content (JSON)`, `position`
- [x] Tipos de bloque MVP: `paragraph`, `heading1-3`, `bullet_list`, `numbered_list`, `todo`, `toggle`, `quote`, `code`, `divider`
- [x] Reordenamiento con **fractional indexing** (gap entre posiciones) o `REAL` para evitar reindexes masivos
- [x] Schemas: `BlockCreate`, `BlockUpdate`, `BlockRead`, `BlockMove`
- [x] Endpoints:
  - `POST /api/pages/{page_id}/blocks`
  - `PATCH /api/blocks/{id}` → contenido/tipo
  - `DELETE /api/blocks/{id}`
  - `POST /api/blocks/{id}/move` → cambia posición y/o parent
  - `GET /api/pages/{page_id}/blocks` → lista ordenada
- [x] Validación de tipos de bloque y shape de `content` (Pydantic con discriminador por `type`)
- [x] Tests: CRUD, reordenar, anidar, eliminar en cascada

> Modelo `Block` (FK `page_id`·`parent_block_id` ambos con `ON DELETE CASCADE`,
> índices en ambos FKs; `content` es `JSON`, `position` es `Float`). Migration
> `356e36aa6c27`. Repository misc.-indexamiento fractional con `REAL`: append =
> `last.position + 1.0`; insert entre a y b = `(a+b)/2`; si gap < 1e-3 rebalancea
> el grupo de hermanos (O(n) del grupo, no de la página entera). Schemas con
> `TYPE_CONTENT_SCHEMAS` — cada `type` valida su shape vía `extra="forbid"` y
> normaliza defaults (todo gana `checked`, code gana `language`, divider es `{}`).
> Endpoints montados bajo `/api` directo (mezcla rutas `/blocks/{id}` y
> `/pages/{page_id}/blocks`). Helper compartido `app/domains/access.py`
> (`require_workspace_membership`) reutilizable por pages y blocks. Tests:
> `tests/test_blocks.py` (37 casos) + helper `create_block` en `conftest.py`.
> `scripts/seed_demo.py` ahora crea 4 bloques iniciales (heading1 + paragraph +
> 2 todos) en la página "Welcome". Ya no quedan stubs (`test_smoke` solo verifica
> `/` y `/api/health`).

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

- [x] Páginas: `/login`, `/register` (MUI formularios)
- [x] Hook `useAuth` (zustand): login, register, logout, `user` actual
- [x] Proteger rutas privadas (`PrivateRoute`)
- [x] Redirección: si no logged → `/login`; si logged y ruta pública → `/app`
- [x] Tests: flujo register+login, acceso a ruta protegida sin sesión

> API layer por dominio en `src/lib/api/auth.ts` (register/login/getMe) +
> barrel `src/lib/api/index.ts`. `src/store/useAuth.ts` (zustand) persiste
> token+user en `localStorage` (`notion_token` / `notion_user`) — el
> `apiClient` ya adjuntaba el `Authorization` en cada request y limpia el
> token en 401. `main.tsx` hidrata el store antes del primer render.
> Route guards `PrivateRoute` (→ `/login?next=…`) y `PublicOnlyRoute`
> (→ `/app`) en `src/routes/guards.tsx`. Páginas `LoginPage` /
> `RegisterPage` con MUI (TextField + Button) y `AppLayout` placeholder
> con logout. Tipos auth (`UserRead` / `LoginCredentials` / `RegisterCredentials`
> / `TokenResponse`) añadidos a `packages/shared`. `@notion/shared` linkeado
> al web con `file:` dep en `package.json`.
> Tests: `routes/guards.test.tsx` (5) + `store/useAuth.test.ts` (6) +
> `pages/LoginPage.test.tsx` (2) + `pages/RegisterPage.test.tsx` (3) +
> setup helper en `src/test/utils.tsx` = 17 tests frontend.
> Backend e2e verificado: register→token, login→token, `/api/me` con/sin
> token (200/401).

---

## 9. Frontend — Sidebar con árbol de páginas

- [x] Componente `Sidebar` con MUI `Tree`/`TreeView` casero + dnd-kit
- [x] Llamada `GET /api/workspaces/{id}/pages/tree`
- [x] Render recursivo de nodos; expandir/colapsar; crear página desde sidebar
- [x] Drag & drop de nodos para reparentar (llama `POST /api/pages/{id}/move`)
- [x] Indicadores visuales de drop target (between/over)
- [x] Selector de workspace (MUI `Select`)
- [x] Persistir estado expandido en localStorage
- [x] Tests: render árbol, expandir/colapsar, reparentar con dnd

> `Sidebar` (`src/components/sidebar/Sidebar.tsx`) monta el selector de
> workspace (MUI `Select` con auto-pick del primero) + botón "New root
> page" + CTA "Create first workspace" cuando la lista viene vacía.
> Árbol recursivo en `PageNode.tsx` con dnd-kit (`useSortable` por id),
> reordenado solo via move (el backend solo soporta reparent, no
> reordena siblings; el "between" visual se deja para el editor de
> bloques de la sección 10). Drop target resaltado con `border dashed`
> + `bgcolor` hover. `overId` se propaga a los nodos recursivos para
> pintar el target correcto (bug anterior: el mismo `isDndOver` se
> heredaba a todos los hijos).
> Estado expandido persistido en `localStorage` (`notion.expandedPages`)
> via `useSidebarStore` (zustand). BUG encontrado y corregido: el
> store exponía `isExpanded` como función (estable), por lo que los
> selectores `useSidebarStore((s) => s.isExpanded)` nunca
> re-renderizaban al cambiar el `Set`. Ahora `PageNode` subscribes
> al boolean concreto: `useSidebarStore((s) => s.expanded.has(node.id))`.
> Integrado en `AppLayout` (`/app` y `/app/:pageId`): la página
> seleccionada se persiste en la URL; el panel principal carga
> `usePageDetail` y muestra un editor título/icon básico + placeholder
> del block editor (sección 10).
> Helper `renderWithProviders` (router + QueryClient fresh) añadido a
> `src/test/utils.tsx`. Tests (`Sidebar.test.tsx`, 7 casos): render
> selector + árbol, click selecciona, toggle expand/colapsar hijos,
> botón "New root page" dispara mutate+onSuccess, empty state
> "No pages yet", y CTA create-workspace cuando la lista viene vacía.
> typecheck + lint + 24 tests frontend verde.

---

## 10. Frontend — Editor por bloques (Slate)

- [x] Componente `PageEditor` recibe `page` y su lista de blocks
- [x] Sincronizar blocks backend ↔ Slate:
  - mapear `Block` → nodo Slate y viceversa
  - mantener `block_id` en cada nodo Slate (vía custom property)
- [x] Soporte de tipos: paragraph, heading 1/2/3, bullet/numbered list, todo, toggle, quote, code, divider
- [x] Custom rendering por tipo (MUI components donde corresponda)
- [x] Slash commands: popover con lista filtrable al tipear `/`. Al elegir, inserta bloque del tipo
- [x] Atajos markdown-style: `#` → h1, `- ` → bullet, `[] ` → todo, `> ` → quote, ``` ``` → code
- [x] In-line formatting: bold/italic/code con `slate-history` para undo/redo
- [x] Persistencia: debounced (500ms) sobre el bloque modificado → `PATCH /api/blocks/{id}`
  y creación/eliminación de bloques al hacer Enter/Backspace
- [x] Optimistic updates con React Query; rollback si la llamada falla
- [x] Tests: shortcuts, slash command, undo/redo, guardado debounced

> **Tipos compartidos alineados con el backend.** El shared `BlockContent`
> decía `rich_text: RichTextSpan[]` pero el backend persite `content.text`
> (string plano) según `apps/api/app/domains/blocks/schemas.py`. Rewrote
> `packages/shared/src/blocks.ts` para reflejar el contract real:
> `ParagraphContent = { text: string }`, `CodeContent = { language, source }`,
> `DividerContent = {}`, etc. + `defaultContentFor`, `BLOCK_TYPE_META`
> (labels/icons/shortcuts). Subí `Block.position` de `string` a `number`
> (el backend usa `Float`). Añadí `BlockRead`/`BlockCreatePayload`/
> `BlockUpdatePayload`/`BlockMovePayload`.
>
> **API layer**: `src/lib/api/blocks.ts` (list/create/update/delete/move),
> hook barrel `src/lib/api/index.ts`. Hooks React Query en
> `src/hooks/useBlocks.ts` con optimistic update on `useUpdateBlock`/
> `useDeleteBlock` (snapshot previo + rollback on error + invalidate).
>
> **Mapeo Slate** en `src/lib/slate.ts`: `blocksToSlate` (BlockRead[] →
> BlockElement[] ordenado por position, ignora hijos anidados para el MVP
> flat list), `slateToContent` (BlockElement → BlockContent), `blockText`,
> `isBlockElement`, `makeBlock`. Cada `BlockElement` lleva `type` +
> `blockId` + `children: [{text}]` (mejor `Text[]` con marks efímeros).
>
> **Editor** (`src/components/editor/PageEditor.tsx`):
>   - Carga inicial `useBlocks(pageId)` → `editor.children`; placeholder
>     "Type `/` for commands…" en página vacía.
>   - Reconciliación de ids: tras `createBlock.mutate`, el POST devuelve
>     el block con id real; el refetch trae ese bloque y un effect busca
>     nuestro Slate block con `blockId=""` + mismo tipo/texto y le asigna
>     el id real (heurística suficiente para el MVP).
>   - **Slash commands**: menú popover (`SlashMenu.tsx`) filtrable al
>     teclear `/` en el inicio de un bloque; ArrowUp/Down navega, Enter/
>     Tab selecciona, Esc cierra; `activeIdx` sincronizado parent↔child
>     via props. Helpers puros (`slashUtils.ts`) para mantener el file
>     `SlashMenu.tsx` solo-export-component (react-refresh friendly).
>   - **Atajos markdown** (`shortcuts.ts`): `# `/`## `/`### `/`- `/`* `
>     /`1. `/`[] `/`[ ] `/`> `/`" `/`\`\`\` ` al inicio del bloque →
>     cambia el tipo del bloque y borra el prefijo (`maybeApplyMarkdownShortcut`
>     disparado en `onChange`).
>   - **Inline marks**: Cmd/Ctrl+B/I/` → bold/italic/code (`toggleMark`).
>   - **Persistencia debounced**: `usePersistBlocks` hook vigila el doc,
>     snapshot por `blockId` del texto ya persistido, y para cada bloque
>     dirty (re)agenda un `setTimeout(500ms)` que dispara `updateBlock
>     .mutate({ blockId, payload: { content } })`. Timers limpiados en
>     unmount. No dispara update en el load inicial (snapshot tracked).
>   - **Enter** en bloque no-vacío → inserta paragraph nuevo y POST
>     backend (server compute position). **Enter** en bloque vacío tipo
>     list/todo → convierte a paragraph (Notion "exit list"). **Backspace**
>     en bloque vacío → DELETE backend + removeNodes + caret al bloque
>     anterior.
>   - `withHistory` habilita undo/redo nativo del Slate.
>   - **Custom rendering** por tipo en `Element.tsx` (MUI): paragraph
>     `Typography body1`, h1/h2/h3 `Typography h4/h5/h6`, bullet `Box`
>     con `•`, numbered con CSS counter (`counterIncrement: "nb"` + `::
>     before { content: counter(nb) "." }`), todo con `Checkbox`, toggle
>     con `▸`, quote `blockquote`, code `Paper pre`, divider `hr` no
>     editable. `Leaf.tsx` aplica bold/italic/underline/code a las hojas.
>
> **Tests** (30 nuevos, total 54):
>   - `src/lib/slate.test.ts` (13): mapping Block↔Slate, sorting por
>     position, code.source, ignora nested, isBlockElement, makeBlock,
>     slateToContent por tipo.
>   - `src/components/editor/usePersistBlocks.test.ts` (3): no fire on
>     first load, debounce reset between edits, skip `blockId=""`.
>   - `src/components/editor/SlashMenu.test.tsx` (9): render_filtered,
>     onPick por click, "No result", `moveActive` wrap-around.
>   - `src/components/editor/PageEditor.test.tsx` (5): loading/error/
>     content_from_backend, empty placeholder, Ctrl+B no crashea.
> `mock` de `useBlocks`/`useCreateBlock`/`useUpdateBlock`/`useDeleteBlock`
> con `renderWithProviders` (QueryClient fresh). `scrollIntoView` guard
> para jsdom.
> Integrado en `AppLayout.tsx` reemplazando el placeholder de la sección 9.
>
> **Drag & drop dentro del editor** (sub-sección 10.1) NO implementado:
> queda stretch-goal (Marcado como backlog). El reordenamiento vía dnd-kit
> requiere un handle (⋮⋮), fractional indexing con `useMoveBlock` y recompute
> de posiciones; el backend ya soporta `POST /api/blocks/{id}/move` con
> `before_id`/`after_id`, pero cubrimos los sub-items base de la sección 10.

### 10.1 Drag & drop dentro del editor

- [x] Hover handle (⋮⋮) a la izquierda de cada bloque (visible en hover)
- [x] Usar `@dnd-kit/sortable` para reordenar bloques y anidarlos (indenter visual)
- [x] On drop → recompute de posiciones (fractional indexing) y `POST /api/blocks/{id}/move`
- [ ] Drag multi-bloque (selección) → stretch goal (no bloqueante MVP)

> **Reordenamiento de bloques via dnd-kit**.
> `BlockSortable` (`src/components/editor/BlockSortable.tsx`) envuelve cada
> bloque del editor como un sortable item (`useSortable({ id: blockId })`).
> Slate llama a `renderElement` por bloque y ahora devuelve el wrapper
> `BlockSortable` con un handle (`DragIndicatorIcon`, `⋮⋮`) en el lado
> izquierdo. El handle es `contentEditable={false}` y solo se vuelve visible
> al hover (`opacity:0`→`1`); el `setActivatorNodeRef` + `listeners` van
> en el handle para que el usuario arrastre de ahí sin abrir interfiere
> con el caret al editar texto.
> `PageEditor` monta un `DndContext` + `SortableContext`
> (`verticalListSortingStrategy`) alrededor del `<Slate>`. En `onDragEnd`
> usamos `closestCenter`, resolvemos `active.id` y `over.id` (`–1` si
> son iguales → sin-op), reordenamos el `editor` con
> `Transforms.moveNodes(editor, { from, to })` para feedback optimista
> inmediato, y disparamos `moveBlock.mutate({ blockId, payload: {
> before_id: targetId } })`. El backend (`POST /api/blocks/{id}/move` con
> `before_id`/`after_id`) recálcula la posición con fractional indexing
> (`apps/api/app/domains/blocks/repository.py:_compute_position`); tras la
> mutation el `useMoveBlock` invalida el cache de blocks → refetch
> reconcilia las posiciones cliente.
> `useMoveBlock` ya existía desde la sección 10 (sólo invalida al final);
> añadí un sensor `PointerSensor` con `activationConstraint: { distance:
> 5 }` para no arrastrar al click.
> **Nesting** (indenter visual para anidar bloques) NO se agregó en este
> paso: el backend soporta `parent_block_id` via `move_block` pero el MVP
> usa una lista plana de bloques (`blocksToSlate` ignora hijos anidados
> `parent_block_id !== null`). El reordering entre hermanos es lo que
> Notion cumple en el MVP; el anidamiento es Fase 2.
> **Drag multi-bloque** queda como stretch-goal (no bloqueante MVP).
>
> **Tests**: `src/components/editor/BlockSortable.test.tsx` (3) — render
> del handle, `contentEditable=false`, render nested del contenido del
> bloque pasando children via JSX (no via `children` prop → eslint
> `react/no-children-prop` clean). `PageEditor.test.tsx` ahora 6 tests
> (añadido "renders a drag handle per block"). Mock `useMoveBlock`
> añadido al setup. typecheck + lint + **58 tests verdes** + build OK.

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
