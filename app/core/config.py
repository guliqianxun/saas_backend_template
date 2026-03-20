from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    APP_NAME: str = "My SaaS App"
    API_V1_STR: str = "/api/v1"

    # Redis
    REDIS_URL: str = "redis://localhost:6379/0"

    # Database (PostgreSQL via SQLModel + asyncpg)
    DATABASE_URL: str = "postgresql+asyncpg://saas:saas_secret@localhost:5432/saas"

    # Auth (FastAPI Users, JWT)
    JWT_SECRET: str = "CHANGE_ME_jwt_secret"

    # Storage directories
    UPLOAD_DIR: str = "datas/uploads"
    OUTPUT_DIR: str = "datas/outputs"

    # Task processing — token cost estimate per processed item
    # Override per business logic (e.g. estimated LLM tokens consumed per row).
    TOKENS_PER_ITEM: int = 1

    # Startup reliability
    DB_INIT_MAX_RETRIES: int = 15
    DB_INIT_RETRY_DELAY_SECONDS: float = 2.0

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


settings = Settings()
