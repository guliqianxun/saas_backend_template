import os
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.api import endpoints
from app.api.auth_routes import router as oidc_router
from app.auth import UserCreate, UserRead, UserUpdate, auth_backend, fastapi_users
from app.core.cache import redis_cache
from app.core.config import settings
from app.db.engine import close_db, init_db


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifecycle: connect Redis + DB on startup, close on shutdown."""
    await redis_cache.connect()
    await init_db()
    yield
    await close_db()
    await redis_cache.close()


app = FastAPI(title=settings.APP_NAME, lifespan=lifespan)

# CORS — tighten allow_origins in production
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

_PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_STATIC_DIR = os.path.join(_PROJECT_ROOT, "static")

if os.path.isdir(_STATIC_DIR):
    app.mount("/static", StaticFiles(directory=_STATIC_DIR), name="static")

# Business API router
app.include_router(endpoints.router, prefix=settings.API_V1_STR)

# OIDC / Authentik routes  (/me)
app.include_router(oidc_router, prefix=settings.API_V1_STR)

# Auth routes (FastAPI Users — local JWT, kept for backward compatibility)
app.include_router(
    fastapi_users.get_auth_router(auth_backend),
    prefix="/api/v1/auth",
    tags=["auth"],
)
app.include_router(
    fastapi_users.get_register_router(UserRead, UserCreate),
    prefix="/api/v1/auth",
    tags=["auth"],
)
app.include_router(
    fastapi_users.get_users_router(UserRead, UserUpdate),
    prefix="/api/v1/users",
    tags=["users"],
)


@app.get("/")
async def read_root():
    index_path = os.path.join(_STATIC_DIR, "index.html")
    if os.path.isfile(index_path):
        return FileResponse(index_path, media_type="text/html")
    return {"message": f"Welcome to {settings.APP_NAME}"}


@app.get("/admin", include_in_schema=False)
@app.get("/admin/{admin_path:path}", include_in_schema=False)
async def read_admin(admin_path: str = ""):
    admin_index_path = os.path.join(_STATIC_DIR, "admin.html")
    if os.path.isfile(admin_index_path):
        return FileResponse(admin_index_path, media_type="text/html")
    return {"message": "Admin console is not available in this deployment"}


@app.get("/health")
@app.get("/healthz")
async def health_check():
    """Health endpoint for container orchestration."""
    return {
        "status": "ok",
        "redis": redis_cache.is_available,
    }
