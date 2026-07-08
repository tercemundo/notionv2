# Makefile convenience entrypoints. Run from repo root.

.PHONY: help install install-api install-web dev dev-api dev-web \
        lint lint-api lint-web test test-api test-web format build \
        docker-up docker-down clean

help:
	@echo "Targets:"
	@echo "  install        install backend + frontend deps"
	@echo "  dev            run api and web together (needs two terminals; use docker-up for one shot)"
	@echo "  lint           run linters on all apps"
	@echo "  test           run all tests"
	@echo "  docker-up      docker compose up --build"
	@echo "  docker-down    docker compose down"
	@echo "  clean          remove build artifacts"

install: install-api install-web

install-api:
	cd apps/api && python3 -m venv .venv && . .venv/bin/activate && pip install -e ".[dev]"

install-web:
	cd apps/web && npm install --no-audit --no-fund

dev-api:
	cd apps/api && . .venv/bin/activate && uvicorn app.main:app --reload --port 8000

dev-web:
	cd apps/web && npm run dev

dev: dev-api dev-web

lint: lint-api lint-web

lint-api:
	cd apps/api && . .venv/bin/activate && ruff check . && ruff format --check .

lint-web:
	cd apps/web && npm run lint && npm run format:check && npm run typecheck

test: test-api test-web

test-api:
	cd apps/api && . .venv/bin/activate && pytest -q

test-web:
	cd apps/web && npm test

format:
	cd apps/api && . .venv/bin/activate && ruff format .
	cd apps/web && npm run format

docker-up:
	docker compose up --build

docker-down:
	docker compose down

clean:
	find . -type d -name '__pycache__' -prune -exec rm -rf {} +
	rm -rf apps/api/.pytest_cache apps/api/.ruff_cache apps/api/.mypy_cache
	rm -rf apps/web/dist apps/web/coverage apps/web/node_modules/.vite
