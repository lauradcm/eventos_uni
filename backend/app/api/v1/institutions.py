"""Endpoints `/institutions` — ver api.md sección 3.

`GET /institutions/me` NO está en api.md: se agrega porque ni la pantalla
"en espera de aprobación" ni la de "configuración de institución" pueden
funcionar sin que el admin pueda leer el estado/datos completos de su propia
institución (api.md solo define `GET /institutions/{id}`, que devuelve datos
públicos reducidos, y `PATCH /institutions/me`, que edita pero no lee).
"""

from fastapi import APIRouter, Depends, status

from app.dependencies.auth import require_role
from app.models.enums import Rol
from app.models.user import User
from app.schemas.institution import (
    CreateStaffRequest,
    InstitutionMe,
    InstitutionPublic,
    RegisterInstitutionRequest,
    RegisterInstitutionResponse,
    RejectInstitutionRequest,
    UpdateInstitutionRequest,
    UpdateStaffRequest,
)
from app.schemas.user import UserPublic
from app.services import institution_service

router = APIRouter(prefix="/institutions", tags=["institutions"])


@router.post("", response_model=RegisterInstitutionResponse, status_code=status.HTTP_201_CREATED)
async def register_institution(data: RegisterInstitutionRequest) -> RegisterInstitutionResponse:
    return await institution_service.register(data)


@router.get("/me", response_model=InstitutionMe)
async def get_my_institution(
    current_user: User = Depends(require_role(Rol.ADMIN_INSTITUCION)),
) -> InstitutionMe:
    return await institution_service.get_mine(current_user)


@router.patch("/me", response_model=InstitutionMe)
async def update_my_institution(
    data: UpdateInstitutionRequest,
    current_user: User = Depends(require_role(Rol.ADMIN_INSTITUCION)),
) -> InstitutionMe:
    return await institution_service.update_mine(current_user, data)


@router.get("/me/staff", response_model=list[UserPublic])
async def list_my_staff(
    current_user: User = Depends(require_role(Rol.ADMIN_INSTITUCION)),
) -> list[UserPublic]:
    return await institution_service.list_staff(current_user)


@router.post("/me/staff", response_model=UserPublic, status_code=status.HTTP_201_CREATED)
async def create_staff(
    data: CreateStaffRequest,
    current_user: User = Depends(require_role(Rol.ADMIN_INSTITUCION)),
) -> UserPublic:
    return await institution_service.create_staff(current_user, data)


@router.patch("/me/staff/{user_id}", response_model=UserPublic)
async def update_staff(
    user_id: str,
    data: UpdateStaffRequest,
    current_user: User = Depends(require_role(Rol.ADMIN_INSTITUCION)),
) -> UserPublic:
    return await institution_service.update_staff(current_user, user_id, data)


@router.get("/pending", response_model=list[InstitutionMe])
async def list_pending_institutions(
    _current_user: User = Depends(require_role(Rol.SUPER_ADMIN)),
) -> list[InstitutionMe]:
    return await institution_service.list_pending()


@router.get("/{institution_id}", response_model=InstitutionPublic)
async def get_institution_public(institution_id: str) -> InstitutionPublic:
    return await institution_service.get_public(institution_id)


@router.patch("/{institution_id}/approve", response_model=InstitutionMe)
async def approve_institution(
    institution_id: str,
    current_user: User = Depends(require_role(Rol.SUPER_ADMIN)),
) -> InstitutionMe:
    return await institution_service.approve(current_user, institution_id)


@router.patch("/{institution_id}/reject", response_model=InstitutionMe)
async def reject_institution(
    institution_id: str,
    data: RejectInstitutionRequest,
    current_user: User = Depends(require_role(Rol.SUPER_ADMIN)),
) -> InstitutionMe:
    return await institution_service.reject(current_user, institution_id, data)


@router.patch("/{institution_id}/suspend", response_model=InstitutionMe)
async def suspend_institution(
    institution_id: str,
    current_user: User = Depends(require_role(Rol.SUPER_ADMIN)),
) -> InstitutionMe:
    return await institution_service.suspend(current_user, institution_id)
