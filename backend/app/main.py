"""Entrypoint FastAPI — UniEventos backend."""

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app.api.v1.router import api_router
from app.core.config import get_settings
from app.core.exceptions import register_exception_handlers
from app.core.storage import UPLOADS_DIR
from app.db.client import init_db, ping_db


@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_db()
    yield


app = FastAPI(title="UniEventos API", version="0.1.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

register_exception_handlers(app)

# MOCK/STUB de almacenamiento (STORAGE_PROVIDER=local, ver core/storage.py):
# sirve las imágenes de verificación de documento como archivos estáticos.
UPLOADS_DIR.mkdir(parents=True, exist_ok=True)
app.mount("/uploads", StaticFiles(directory=UPLOADS_DIR), name="uploads")

app.include_router(api_router, prefix="/api/v1")


@app.get("/health")
async def health():
    settings = get_settings()
    db_ok = await ping_db()
    return {
        "status": "ok",
        "db": "connected" if db_ok else "disconnected",
        "environment": settings.environment,
    }
