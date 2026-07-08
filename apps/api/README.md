# Backend — Notion API (FastAPI)

Modular monolith FastAPI + SQLAlchemy 2.0 async + Alembic + SQLite.

## Quickstart

### Sin docker

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
cp .env.example .env            # editá SECRET_KEY antes de salir de dev
alembic upgrade head             # crea notion.db con el schema
uvicorn app.main:app --reload --port 8000
```

- API: http://localhost:8000
- Docs OpenAPI: http://localhost:8000/docs

### Con docker

Desde la raíz del monorepo:

```bash
docker compose up --build api
```

## Estructura

```
apps/api/app/
  core/        config, db, security, deps (DI)
  domains/
    auth/      (stub)
    users/     (stub)
    workspaces/(stub)
    pages/     (stub)
    blocks/    (stub)
  main.py      entrypoint FastAPI
apps/api/alembic/    migrations
apps/api/tests/      pytest
```

Cada dominio debe proveer, cuando se implemente:
- `models.py`    — SQLAlchemy models
- `schemas.py`   — Pydantic schemas
- `router.py`    — FastAPI router
- `service.py`   — lógica de negocio (cuando amerite)

## Migrations

```bash
# autogenerar a partir de modelos en app.core.db.Base
alembic revision --autogenerate -m "<mensaje>"

# aplicar
alembic upgrade head

# rollback uno
alembic downgrade -1
```

> Importante: importar todos los modelos en `alembic/env.py` (verificado en el init).

## Cómo correr los tests

```bash
pytest
```

## Config

Variables de entorno (ver `.env.example`):
- `SECRET_KEY`  — JWT signing key (¡cambiar en prod!)
- `DATABASE_URL` — SQLite por defecto; Postgres en V2
- `ACCESS_TOKEN_EXPIRE_MINUTES`
- `CORS_ORIGINS` — lista separada por comas

## Convenciones

- `ruff check .` y `ruff format .` reemplazan a flake8/isort/black.
- Tipado estricto con mypy (--strict).
- Nunca modificar schema a mano: siempre Alembic.
