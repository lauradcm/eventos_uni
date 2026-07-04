"""Endpoints `/verification` — cola de revisión manual de documento (CU-32),
ver api.md sección 9."""

from fastapi import APIRouter, Depends

from app.dependencies.auth import require_role
from app.models.enums import Rol
from app.models.user import User
from app.schemas.document_verification import (
    DocumentVerificationPendingItem,
    DocumentVerificationPublic,
    RejectVerificationRequest,
)
from app.services import verification_service

router = APIRouter(prefix="/verification", tags=["verification"])


@router.get("/pending", response_model=list[DocumentVerificationPendingItem])
async def list_pending_verifications(
    current_user: User = Depends(require_role(Rol.ADMIN_INSTITUCION)),
) -> list[DocumentVerificationPendingItem]:
    return await verification_service.list_pending(current_user)


@router.patch("/{verification_id}/approve", response_model=DocumentVerificationPublic)
async def approve_verification(
    verification_id: str,
    current_user: User = Depends(require_role(Rol.ADMIN_INSTITUCION)),
) -> DocumentVerificationPublic:
    return await verification_service.approve(current_user, verification_id)


@router.patch("/{verification_id}/reject", response_model=DocumentVerificationPublic)
async def reject_verification(
    verification_id: str,
    data: RejectVerificationRequest,
    current_user: User = Depends(require_role(Rol.ADMIN_INSTITUCION)),
) -> DocumentVerificationPublic:
    return await verification_service.reject(current_user, verification_id, data)
