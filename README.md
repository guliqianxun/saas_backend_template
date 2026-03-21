# FastAPI × Authentik — Self-Hosted B2C SaaS Backend Template

> A production-ready FastAPI backend template for self-hosted B2C SaaS.
> Authentication is delegated to **[Authentik](https://goauthentik.io/)** via OIDC/OAuth2 — your app never handles passwords.

---

## Table of Contents

1. [Architecture Overview](#architecture-overview)
2. [Directory Structure](#directory-structure)
3. [Quick Start (Local Development)](#quick-start-local-development)
4. [Docker Compose — One-Command Start](#docker-compose--one-command-start)
5. [Connecting Authentik (Step-by-Step)](#connecting-authentik-step-by-step)
6. [Environment Variables Reference](#environment-variables-reference)
7. [Key Endpoints](#key-endpoints)
8. [Extending the Template](#extending-the-template)
9. [Tooling & CI](#tooling--ci)
10. [Admin UI (Optional)](#admin-ui-optional)
11. [Production Checklist](#production-checklist)

---

## Architecture Overview

```
┌──────────────────────────────────────────────────────┐
│                     Browser / Mobile                  │
└────────────┬──────────────────────────┬──────────────┘
             │ OIDC Login redirect       │ API calls (Bearer JWT)
             ▼                           ▼
   ┌──────────────────┐        ┌───────────────────────┐
   │    Authentik     │        │   FastAPI Backend      │
   │  (OIDC Provider) │        │                        │
   │                  │        │  /api/v1/me   ← /me    │
   │  Issues JWT      │        │  /healthz              │
   │  access tokens   │        │  /api/v1/...  (biz.)   │
   └──────────────────┘        │                        │
             │                 │  Validates JWT via     │
             │  JWKS fetch     │  Authentik JWKS        │
             └────────────────►│  (PyJWT + discovery)   │
                               └───────┬───────┬────────┘
                                       │       │
                               ┌───────┘       └──────────┐
                               ▼                           ▼
                        ┌────────────┐            ┌──────────────┐
                        │ PostgreSQL │            │    Redis     │
                        │ (data)     │            │  (cache)     │
                        └────────────┘            └──────────────┘
```

**Auth flow in 30 seconds:**

1. Your frontend redirects the user to Authentik's login page.
2. After login, Authentik issues an **OIDC access token (JWT)**.
3. The frontend sends the token as `Authorization: Bearer <token>` to this API.
4. The API fetches Authentik's **JWKS** (public keys) via OIDC discovery and validates the JWT locally — no round-trip to Authentik per request.

---

## Directory Structure

```
.
├── app/
│   ├── main.py                  # FastAPI app, middleware, routers, lifespan
│   ├── api/
│   │   ├── auth_routes.py       # OIDC routes: GET /me
│   │   └── endpoints.py         # Business API endpoints
│   ├── auth/
│   │   └── users.py             # FastAPI Users (local JWT, backward compat.)
│   ├── core/
│   │   ├── config.py            # pydantic-settings: all env vars in one place
│   │   ├── oidc.py              # Authentik JWKS fetcher + JWT validator
│   │   └── cache.py             # Redis helper
│   ├── db/
│   │   ├── engine.py            # SQLAlchemy async engine + session factory
│   │   ├── models.py            # SQLModel table definitions
│   │   └── repository.py        # Data access helpers
│   ├── schemas/                 # Pydantic request/response models
│   └── services/
│       ├── task_service.py      # Task orchestration
│       └── task_processing/     # Plugin-based processor architecture
│           ├── plugins/         # Drop a .py here to add a new processor
│           ├── registry.py      # Auto-discovers plugins
│           ├── base.py          # Base types
│           └── adapters.py      # I/O adapters (Excel, …)
├── alembic/                     # Database migrations
│   └── versions/
├── frontend/
│   ├── admin/                   # Optional Vue 3 admin UI (see Admin UI section)
│   ├── Dockerfile
│   └── nginx.conf
├── static/                      # Served at /static — landing page assets
├── tests/
├── .env.example                 # Copy → .env, fill in your values
├── docker-compose.yml           # One-command local stack
├── Makefile                     # Common dev shortcuts
└── pyproject.toml               # Dependencies + ruff config
```

---

## Quick Start (Local Development)

### Prerequisites

- Python ≥ 3.11 (with [uv](https://github.com/astral-sh/uv) recommended, or plain pip)
- PostgreSQL + Redis **OR** use Docker Compose (easiest)

### 1 — Clone & Configure

```bash
git clone https://github.com/guliqianxun/saas_backend_template.git
cd saas_backend_template
cp .env.example .env
```

Edit `.env`.  For local development **without** Authentik set:

```dotenv
DEV_MODE_SKIP_AUTH=true   # /me returns a synthetic dev@example.com user
```

> **Never** set `DEV_MODE_SKIP_AUTH=true` in production.

### 2 — Install Dependencies

```bash
# with uv (recommended)
uv sync --group dev

# or with plain pip
pip install -e ".[dev]"
```

### 3 — Start PostgreSQL + Redis (via Docker)

```bash
docker compose up postgres redis -d
```

### 4 — Run Migrations

```bash
make migrate          # or: uv run alembic upgrade head
```

### 5 — Start the API

```bash
make dev              # or: uv run uvicorn app.main:app --reload
```

Open:

| URL | Purpose |
|---|---|
| `http://localhost:8000/docs` | Swagger UI |
| `http://localhost:8000/healthz` | Health check |
| `http://localhost:8000/api/v1/me` | Current user (needs token or DEV_MODE) |

---

## Docker Compose — One-Command Start

```bash
cp .env.example .env    # fill in at least POSTGRES_PASSWORD and JWT_SECRET
docker compose up --build
```

Services started:

| Container | Port | Description |
|---|---|---|
| `saas-api` | 8000 (internal) | FastAPI backend |
| `saas-postgres` | 5432 (internal) | PostgreSQL 16 |
| `saas-redis` | 6379 (internal) | Redis 7 |
| `saas-frontend` | `${FRONTEND_PORT:-3000}` | Nginx + Vue admin UI |

Access via the frontend proxy at `http://localhost:3000`.

---

## Connecting Authentik (Step-by-Step)

### Step 1 — Install Authentik

The simplest way is Docker Compose. See the [official Authentik install guide](https://docs.goauthentik.io/docs/installation/docker-compose).

Once running, open the Authentik Admin UI (typically `https://auth.example.com`).

### Step 2 — Create an Application & Provider

1. **Admin UI → Applications → Providers → Create**
2. Choose **OAuth2/OpenID Connect Provider**
3. Fill in the required fields:

   | Field | Example value |
   |---|---|
   | Name | `saas-backend` |
   | Authorization flow | `default-authorization-flow` |
   | **Client type** | **Confidential** |
   | Redirect URIs/Origins | `http://localhost:3000/callback` (add your prod URL too) |
   | Signing Key | Select your Authentik signing key |
   | Token validity | `hours=1` (adjust as needed) |

4. After saving, note the **Client ID** and **Client Secret**.

5. **Admin UI → Applications → Applications → Create**

   | Field | Value |
   |---|---|
   | Name | `saas-backend` |
   | Slug | `saas-backend` |
   | Provider | the provider you just created |

6. Find your **Issuer URL** — it looks like:
   ```
   https://auth.example.com/application/o/saas-backend/
   ```
   You can copy it from the provider's *OpenID Configuration* tab.

### Step 3 — Configure Scopes

In the provider settings, ensure at least these scopes are selected:
- `openid`
- `email`
- `profile`

For group membership in the JWT, add a **Property Mapping** that includes `groups`.

### Step 4 — Set Backend Environment Variables

In your `.env` (or docker-compose environment block):

```dotenv
AUTHENTIK_ISSUER_URL=https://auth.example.com/application/o/saas-backend/
OIDC_CLIENT_ID=<your-client-id>
OIDC_CLIENT_SECRET=<your-client-secret>
# Optional — restrict which audience is accepted
OIDC_AUDIENCE=
# Make sure this is false in production
DEV_MODE_SKIP_AUTH=false
```

### Step 5 — Verify JWT Validation

The backend automatically:

1. Fetches `{AUTHENTIK_ISSUER_URL}/.well-known/openid-configuration` on first request.
2. Gets the `jwks_uri` from the discovery document.
3. Uses `PyJWT` + the JWKS public keys to validate every Bearer token locally.

Test it:

```bash
# Get a token from Authentik (e.g. via the OIDC device flow or your frontend)
TOKEN="eyJ..."

curl -H "Authorization: Bearer $TOKEN" http://localhost:8000/api/v1/me
# → {"sub": "...", "email": "user@example.com", "name": "...", "groups": [...]}
```

### How JWT Validation Works Internally

```python
# app/core/oidc.py (simplified)
from jwt import PyJWKClient
import jwt

client = PyJWKClient(jwks_uri)          # fetches + caches JWKS
signing_key = client.get_signing_key_from_jwt(token)

claims = jwt.decode(
    token,
    signing_key.key,
    algorithms=["RS256", "ES256"],
    issuer=settings.AUTHENTIK_ISSUER_URL,
    audience=settings.OIDC_AUDIENCE or None,
)
# claims["sub"], claims["email"], claims["groups"], …
```

No secrets are needed to validate — only the **public** keys from JWKS are used.

---

## Environment Variables Reference

| Variable | Required | Default | Description |
|---|---|---|---|
| `APP_NAME` | No | `My SaaS App` | Application display name |
| `API_V1_STR` | No | `/api/v1` | API version prefix |
| `DATABASE_URL` | Yes | — | PostgreSQL async URL (`postgresql+asyncpg://...`) |
| `POSTGRES_USER` | Yes | `saas` | Used by the postgres container |
| `POSTGRES_PASSWORD` | Yes | — | Used by the postgres container |
| `POSTGRES_DB` | Yes | `saas` | Used by the postgres container |
| `REDIS_URL` | No | `redis://localhost:6379/0` | Redis connection URL |
| `JWT_SECRET` | Yes* | — | Secret for local FastAPI Users JWT (*not needed if only using Authentik OIDC) |
| **`AUTHENTIK_ISSUER_URL`** | No | `""` | Authentik issuer URL — enables OIDC when set |
| `OIDC_CLIENT_ID` | OIDC only | `""` | OAuth2 client ID from Authentik |
| `OIDC_CLIENT_SECRET` | OIDC only | `""` | OAuth2 client secret from Authentik |
| `OIDC_AUDIENCE` | No | `""` | Expected `aud` claim (leave empty to skip check) |
| `OIDC_LEEWAY` | No | `10` | Clock skew tolerance in seconds |
| **`DEV_MODE_SKIP_AUTH`** | No | `false` | **Dev only** — bypass all token checks |
| `UPLOAD_DIR` | No | `datas/uploads` | File upload directory |
| `OUTPUT_DIR` | No | `datas/outputs` | Task output directory |
| `TOKENS_PER_ITEM` | No | `1` | Cost estimate per processed row |
| `FRONTEND_PORT` | No | `3000` | Port exposed by the nginx container |

---

## Key Endpoints

| Method | Path | Auth | Description |
|---|---|---|---|
| `GET` | `/healthz` | None | Health check — returns `{"status": "ok"}` |
| `GET` | `/health` | None | Alias for `/healthz` |
| `GET` | `/api/v1/me` | Bearer JWT (OIDC) | Current user identity from token |
| `GET` | `/api/v1/processors` | Bearer JWT | List available task processors |
| `POST` | `/api/v1/tasks` | Bearer JWT | Submit a task |
| `GET` | `/api/v1/tasks/{id}` | Bearer JWT | Get task status |
| `POST` | `/api/v1/auth/login` | None | Local JWT login (FastAPI Users fallback) |
| `POST` | `/api/v1/auth/register` | None | Local account registration (fallback) |

Full interactive docs at `http://localhost:8000/docs`.

---

## Extending the Template

### Adding a Business Processor

Drop a file into `app/services/task_processing/plugins/`:

```python
# app/services/task_processing/plugins/my_processor.py
from app.services.task_processing.base import BaseStrategy, TaskRowInput, TaskRowOutput, TaskProcessingContext

class MyProcessor(BaseStrategy):
    key = "my_processor"
    display_name = "My Processor"
    description = "Does something useful."
    supported_extensions = [".xlsx"]

    async def process_row(self, row: TaskRowInput, ctx: TaskProcessingContext) -> TaskRowOutput:
        result = row.text.upper()  # your logic here
        return TaskRowOutput(output_value=result)
```

The registry auto-discovers it on startup.  Check it with:

```
GET /api/v1/processors  →  [..., {"key": "my_processor", ...}]
```

### Adding an Authenticated Endpoint

```python
from fastapi import APIRouter, Depends
from app.core.oidc import require_oidc_user, OIDCUser

router = APIRouter()

@router.get("/my-resource")
async def my_resource(user: OIDCUser = Depends(require_oidc_user)):
    return {"owner": user.sub, "email": user.email}
```

### Database Migrations

```bash
# After editing app/db/models.py:
make makemig MSG="add_subscription_table"
make migrate
```

---

## Tooling & CI

### Linting & Formatting

```bash
make lint     # ruff check
make format   # ruff format
```

### Tests

```bash
make test     # pytest -v
```

### Pre-commit (optional)

```bash
pip install pre-commit
pre-commit install
```

Runs `ruff` lint + format check on every commit.

### GitHub Actions CI

`.github/workflows/ci.yml` runs on every push/PR:
- `ruff check` — linting
- `ruff format --check` — formatting
- `pytest` — tests

---

## Admin UI (Optional)

The `frontend/admin/` directory contains a **Vue 3 + Naive UI** admin dashboard.

It is an **optional add-on** — the backend API works without it.

### Start in Development

```bash
cd frontend/admin
npm ci
npm run dev
# → http://localhost:3100/admin/
```

Vite proxies `/api` requests to `http://localhost:8000`.

### Build & Deploy

```bash
npm run build   # outputs to frontend/admin/dist/
```

The `docker compose up` command builds the frontend image and serves it via Nginx on `${FRONTEND_PORT:-3000}`.

### Frontend ↔ Backend Auth

The admin UI currently uses the **local FastAPI Users JWT** for login (email + password).
To connect it to Authentik, implement the [OIDC Authorization Code Flow](https://docs.goauthentik.io/docs/providers/oauth2/) in the frontend and pass the resulting token as `Authorization: Bearer <token>`.

---

## Production Checklist

- [ ] Replace all placeholder values in `.env` (especially `JWT_SECRET`, `POSTGRES_PASSWORD`)
- [ ] Set `DEV_MODE_SKIP_AUTH=false`
- [ ] Set `AUTHENTIK_ISSUER_URL`, `OIDC_CLIENT_ID`, `OIDC_CLIENT_SECRET`
- [ ] Restrict CORS `allow_origins` in `app/main.py` to your actual domain(s)
- [ ] Run `alembic upgrade head` before first deploy
- [ ] Use a secrets manager (Vault, AWS Secrets Manager, etc.) for credentials
- [ ] Enable HTTPS (via reverse proxy: Caddy, nginx, Traefik, Coolify, etc.)
- [ ] Set up log aggregation and error tracking (Sentry, Loki, etc.)
- [ ] Review Authentik's [production hardening guide](https://docs.goauthentik.io/docs/installation/configuration)

---

## License

MIT — see [LICENSE](LICENSE) if present, or use freely for commercial and non-commercial projects.
