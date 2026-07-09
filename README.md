# Notion Clone

Monorepo del clon de Notion. Stack:

- **Frontend:** React 18 + Vite + TypeScript + Material UI v5
- **Drag & drop:** @dnd-kit (core, sortable, modifiers)
- **Editor por bloques:** Slate + slate-react + slate-history
- **Server state:** @tanstack/react-query · **Client state:** zustand · **HTTP:** axios
- **Backend:** FastAPI + Pydantic v2 + SQLAlchemy 2.0 async + Alembic + SQLite
- **Tests:** pytest (backend) · vitest + Playwright (frontend)
- **CI:** GitHub Actions · **Linters:** ruff (py) · ESLint + Prettier (ts)

El alcance de este scaffold cubre el MVP de `todo.md` (Fase 0 + 1):
auth, workspaces, páginas anidadas, editor por bloques con slash commands y drag & drop.
El resto de las fases (colaboración en tiempo real, databases tipo Notion, vistas,
permisos avanzados, search, automatizaciones, API pública) están en el backlog de `todo.md`.

## Estructura

```
notion/
├─ apps/
│  ├─ api/            FastAPI backend (modular monolith)
│  │  ├─ app/
│  │  │  ├─ core/    config, db, security, deps
│  │  │  ├─ domains/ auth, users, workspaces, pages, blocks  (stubs)
│  │  │  └─ main.py  FastAPI app
│  │  ├─ alembic/    migrations
│  │  ├─ tests/
│  │  └─ pyproject.toml
│  └─ web/            React + Vite frontend
│     ├─ src/         pages, components, lib, store, theme
│     ├─ e2e/         Playwright
│     └─ package.json
├─ packages/
│  └─ shared/         tipos/contratos compartidos (TS)
├─ .github/workflows/ CI
├─ docker-compose.yml
├─ Makefile
└─ todo.md
```

## Quickstart

### Opción A — Docker (un solo comando)

```bash
docker compose up --build
# web:  http://localhost:5173
# api:  http://localhost:8000  (docs en /docs)
```

### Opción B — Local sin Docker

```bash
# Backend
cd apps/api
python3 -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
cp .env.example .env                # editá SECRET_KEY antes de salir de dev
alembic upgrade head                 # crea notion.db con el schema
uvicorn app.main:app --reload --port 8000

# (opcional) seed de usuario demo
python -m scripts.seed_demo          # crea demo@example.com / demopass123

# Frontend (en otra terminal)
cd apps/web
npm install
npm run dev                          # http://localhost:5173  (proxy /api → :8000)
```

### Atajos con Make

```bash
make install      # instala deps de ambos apps
make lint         # ruff + eslint + prettier + tsc
make test         # pytest + vitest
make docker-up    # docker compose up --build
```

## Scripts útiles por app

Ver `apps/api/README.md` y `apps/web/README.md`.

## Migraciones (backend)

```bash
# autogenerar a partir de los modelos en app.core.db.Base
cd apps/api && alembic revision --autogenerate -m "<mensaje>"
alembic upgrade head
```

> Importante: importar todos los modelos en `alembic/env.py` para que sean detectados.
> El init ya deja el hook listo; solo hay que descomentar/agregar los imports cuando se
> agreguen modelos en cada dominio.

## Estado actual

- [x] Scaffolding monorepo, configs, tooling, docker, CI, pre-commit.
- [x] Backend: app FastAPI levanta con healthcheck + Alembic.
- [x] Backend: dominio **auth + users** completo (register/login/me + JWT HS256 + bcrypt + migration `users`).
- [x] Backend: dominio **workspaces** completo (create/list/detail + memberships + policy miembros + migration).
- [x] Backend: dominio **pages** completo (CRUD + tree + move + delete cascade + cycle check + migration).
- [x] Backend: dominio **blocks** completo (CRUD + fractional indexing + 11 tipos + content validation + migration).
- [x] Frontend: Vite app levanta con MUI, theme, router, React Query providers.
- [x] Frontend Auth (login/register + `useAuth` + `PrivateRoute`). Ver `todo.md` sección 8.
- [ ] Frontend Sidebar + árbol de páginas + dnd. Ver `todo.md` sección 9.
- [ ] Frontend Editor por bloques (Slate) + slash commands + drag & drop. Ver `todo.md` sección 10.
- [ ] E2E flujo feliz + coverage. Ver `todo.md` secciones 11–12.

> **Backend MVP completo** (5 dominios · 86 tests · 4 migrations · seed demo).
> **Frontend Auth completo** (login/register/logout + guards + 17 tests).
> Próximo paso sugerido: arrancar el sidebar con árbol de páginas (sección 9).

## Decisiones técnicas acotadas al MVP

| Decisión | Valor | Notas |
|---|---|---|
| Editor | Slate | Bloques custom + slash commands manejables |
| Drag & drop | @dnd-kit | Sidebar árbol + bloques |
| UI | MUI v5 + Emotion | Estilo Notion vía tema custom |
| Server state | @tanstack/react-query | Caching + optimistic |
| Client state | zustand | Auth + UI efímera |
| Backend | FastAPI (modular monolith) | Domain folders, core compartido |
| ORM | SQLAlchemy 2.0 tipado | async-ready para V2 |
| DB | SQLite | Cambiar a Postgres en V2 (solo DATABASE_URL) |
| Migrations | Alembic | Nunca tocar schema a mano |
| Auth | JWT HS256 | Rotar a refresh tokens en V2 |
| Realtime | Sin websocket en MVP | Se agrega en V2 |
