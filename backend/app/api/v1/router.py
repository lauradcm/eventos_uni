"""Agrega todos los routers de la API v1."""

from fastapi import APIRouter

from app.api.v1.abuse_reports import router as abuse_reports_router
from app.api.v1.auth import router as auth_router
from app.api.v1.events import router as events_router
from app.api.v1.institutions import router as institutions_router
from app.api.v1.notifications import router as notifications_router
from app.api.v1.platform import router as platform_router
from app.api.v1.registrations import router as registrations_router
from app.api.v1.reviews import router as reviews_router
from app.api.v1.users import router as users_router
from app.api.v1.verification import router as verification_router

api_router = APIRouter()
api_router.include_router(auth_router)
api_router.include_router(users_router)
api_router.include_router(institutions_router)
api_router.include_router(verification_router)
api_router.include_router(events_router)
api_router.include_router(registrations_router)
api_router.include_router(reviews_router)
api_router.include_router(notifications_router)
api_router.include_router(abuse_reports_router)
api_router.include_router(platform_router)
