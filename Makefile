.PHONY: help up down build logs migrate test lint format install dev

# ── Default ────────────────────────────────────────────────────────────────────
help:
	@echo ""
	@echo "  SaaS Backend Template — common commands"
	@echo ""
	@echo "  Docker Compose"
	@echo "  ─────────────────────────────────────────────────────"
	@echo "  make up          Start all services (detached)"
	@echo "  make down        Stop and remove containers"
	@echo "  make build       Rebuild images"
	@echo "  make logs        Tail api container logs"
	@echo ""
	@echo "  Database"
	@echo "  ─────────────────────────────────────────────────────"
	@echo "  make migrate     Apply all pending Alembic migrations"
	@echo "  make makemig     Generate a new Alembic revision"
	@echo ""
	@echo "  Development"
	@echo "  ─────────────────────────────────────────────────────"
	@echo "  make install     Install dependencies (uv sync)"
	@echo "  make dev         Run FastAPI dev server (hot-reload)"
	@echo "  make test        Run pytest"
	@echo "  make lint        Run ruff linter"
	@echo "  make format      Run ruff formatter"
	@echo ""

# ── Docker Compose ─────────────────────────────────────────────────────────────
up:
	docker compose up -d

down:
	docker compose down

build:
	docker compose build

logs:
	docker compose logs -f api

# ── Database ───────────────────────────────────────────────────────────────────
migrate:
	uv run alembic upgrade head

makemig:
	uv run alembic revision --autogenerate -m "$(MSG)"

# ── Development ────────────────────────────────────────────────────────────────
install:
	uv sync --group dev

dev:
	uv run uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

test:
	uv run pytest -v

lint:
	uv run ruff check app tests

format:
	uv run ruff format app tests
