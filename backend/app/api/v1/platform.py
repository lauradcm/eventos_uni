"""Endpoints `/platform` — ver api.md sección 11."""

from fastapi import APIRouter, Depends

from app.dependencies.auth import require_role
from app.models.enums import Rol
from app.models.user import User
from app.schemas.report import PlatformMetrics
from app.services import platform_service

router = APIRouter(prefix="/platform", tags=["platform"])


@router.get("/metrics", response_model=PlatformMetrics)
async def get_platform_metrics(
    _current_user: User = Depends(require_role(Rol.SUPER_ADMIN)),
) -> PlatformMetrics:
    return await platform_service.get_platform_metrics()
