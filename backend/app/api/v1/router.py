"""Agrega todos los routers de la API v1.

Los routers de módulos posteriores (events, ...) se agregan a partir de
Fase 4 según ROADMAP.md.
"""

from fastapi import APIRouter

from app.api.v1.auth import router as auth_router
from app.api.v1.institutions import router as institutions_router
from app.api.v1.users import router as users_router
from app.api.v1.verification import router as verification_router

api_router = APIRouter()
api_router.include_router(auth_router)
api_router.include_router(users_router)
api_router.include_router(institutions_router)
api_router.include_router(verification_router)
