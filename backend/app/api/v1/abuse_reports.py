"""Endpoints `/abuse-reports` — ver api.md sección 10."""

from fastapi import APIRouter, Depends, status

from app.dependencies.auth import get_current_user, require_role
from app.models.enums import Rol
from app.models.user import User
from app.schemas.abuse_report import (
    AbuseReportPublic,
    CreateAbuseReportRequest,
    ResolveAbuseReportRequest,
)
from app.services import abuse_report_service

router = APIRouter(prefix="/abuse-reports", tags=["abuse-reports"])


@router.post("", response_model=AbuseReportPublic, status_code=status.HTTP_201_CREATED)
async def create_report(
    data: CreateAbuseReportRequest,
    current_user: User = Depends(get_current_user),
) -> AbuseReportPublic:
    return await abuse_report_service.create_report(current_user, data)


@router.get("", response_model=list[AbuseReportPublic])
async def list_pending(
    _current_user: User = Depends(require_role(Rol.SUPER_ADMIN)),
) -> list[AbuseReportPublic]:
    return await abuse_report_service.list_pending()


@router.patch("/{report_id}/resolve", response_model=AbuseReportPublic)
async def resolve_report(
    report_id: str,
    data: ResolveAbuseReportRequest,
    current_user: User = Depends(require_role(Rol.SUPER_ADMIN)),
) -> AbuseReportPublic:
    return await abuse_report_service.resolve_report(current_user, report_id, data)
