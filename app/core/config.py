from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    APP_NAME: str = "My SaaS App"
    API_V1_STR: str = "/api/v1"

    # ── Redis ──────────────────────────────────────────────
    REDIS_URL: str = "redis://localhost:6379/0"

    # ── Database (PostgreSQL via SQLModel + asyncpg) ───────
    DATABASE_URL: str = "postgresql+asyncpg://saas:saas_secret@localhost:5432/saas"

    # ── Local Auth (FastAPI Users, JWT fallback) ───────────
    # Used when AUTHENTIK_ISSUER_URL is not set (local dev / legacy mode).
    JWT_SECRET: str = "CHANGE_ME_jwt_secret"

    # ── Authentik OIDC integration ─────────────────────────
    # Set AUTHENTIK_ISSUER_URL to enable OIDC token validation.
    # Leave empty to fall back to the local FastAPI Users JWT mode.
    AUTHENTIK_ISSUER_URL: str = ""
    OIDC_CLIENT_ID: str = ""
    OIDC_CLIENT_SECRET: str = ""
    # Optional: expected audience claim.  Leave empty to skip audience check.
    OIDC_AUDIENCE: str = ""
    # Leeway (seconds) for nbf/exp validation clock skew.
    OIDC_LEEWAY: int = 10

    # ── Development helpers ────────────────────────────────
    # Set to "true" to bypass all token verification in local dev.
    # NEVER enable in production.
    DEV_MODE_SKIP_AUTH: bool = False

    # ── Storage directories ────────────────────────────────
    UPLOAD_DIR: str = "datas/uploads"
    OUTPUT_DIR: str = "datas/outputs"

    # ── Task processing ────────────────────────────────────
    # Token cost estimate per processed item (override per business logic).
    TOKENS_PER_ITEM: int = 1

    # ── Startup reliability ────────────────────────────────
    DB_INIT_MAX_RETRIES: int = 15
    DB_INIT_RETRY_DELAY_SECONDS: float = 2.0

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


settings = Settings()
