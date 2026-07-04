"""Endpoints `/users` — ver api.md sección 2.

Las rutas de `/users/me/document-verification*` viven acá (mismo prefijo
`/users/me`); la cola de revisión manual (`/verification/*`, para
`admin_institucion`) vive en `api/v1/verification.py`.
"""

from fastapi import APIRouter, Depends, File, Form, Query, UploadFile, status

from app.dependencies.auth import get_current_user, require_institution_staff, require_role
from app.models.enums import EstadoCuenta, PermisoStaff, Rol, TipoDocumento
from app.models.user import User
from app.schemas.document_verification import (
    DocumentVerificationPublic,
    DocumentVerificationStatusResponse,
)
from app.schemas.user import (
    ChangePasswordRequest,
    CreateUserRequest,
    UpdateProfileRequest,
    UserPublic,
)
from app.services import user_service, verification_service

router = APIRouter(prefix="/users", tags=["users"])


@router.get("/me", response_model=UserPublic)
async def get_me(current_user: User = Depends(get_current_user)) -> UserPublic:
    return UserPublic.from_user(current_user)


@router.patch("/me", response_model=UserPublic)
async def update_me(
    data: UpdateProfileRequest, current_user: User = Depends(get_current_user)
) -> UserPublic:
    return await user_service.update_profile(current_user, data)


@router.post("/me/change-password", status_code=status.HTTP_204_NO_CONTENT)
async def change_my_password(
    data: ChangePasswordRequest, current_user: User = Depends(get_current_user)
) -> None:
    await user_service.change_password(current_user, data)


@router.delete("/me", status_code=status.HTTP_204_NO_CONTENT)
async def delete_me(current_user: User = Depends(get_current_user)) -> None:
    await user_service.delete_account(current_user)


@router.post("/me/document-verification", response_model=DocumentVerificationPublic)
async def submit_document_verification(
    tipo_documento: TipoDocumento = Form(...),
    imagen: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
) -> DocumentVerificationPublic:
    imagen_bytes = await imagen.read()
    return await verification_service.submit_document(
        current_user, tipo_documento, imagen_bytes, imagen.filename or "documento.jpg"
    )


@router.get("/me/document-verification/status", response_model=DocumentVerificationStatusResponse)
async def get_document_verification_status(
    current_user: User = Depends(get_current_user),
) -> DocumentVerificationStatusResponse:
    return await verification_service.get_status(current_user)


@router.post("", response_model=UserPublic, status_code=status.HTTP_201_CREATED)
async def create_user(
    data: CreateUserRequest,
    current_user: User = Depends(require_institution_staff(PermisoStaff.GESTIONAR_USUARIOS)),
) -> UserPublic:
    return await user_service.create_user(current_user, data)


@router.get("", response_model=list[UserPublic])
async def list_users(
    rol: Rol | None = Query(default=None),
    estado_cuenta: EstadoCuenta | None = Query(default=None),
    q: str | None = Query(default=None),
    current_user: User = Depends(require_institution_staff()),
) -> list[UserPublic]:
    return await user_service.list_users(current_user, rol=rol, estado_cuenta=estado_cuenta, q=q)


@router.patch("/{user_id}/suspend", response_model=UserPublic)
async def suspend_user(
    user_id: str,
    current_user: User = Depends(require_role(Rol.ADMIN_INSTITUCION, Rol.SUPER_ADMIN)),
) -> UserPublic:
    return await user_service.suspend_user(current_user, user_id)
