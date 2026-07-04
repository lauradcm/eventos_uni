"""Endpoints `/users` — solo `GET /users/me` en esta fase.

Se adelanta este único endpoint de api.md sección 2 (en vez de dejarlo
pendiente) porque el criterio de aceptación de Fase 1 pide poder probar el
token contra un endpoint protegido real. El resto de `/users/*` (PATCH,
change-password, delete, document-verification, alta manual institucional)
se implementa en Fase 2/3 según corresponda.
"""

from fastapi import APIRouter, Depends

from app.dependencies.auth import get_current_user
from app.models.user import User
from app.schemas.user import UserPublic

router = APIRouter(prefix="/users", tags=["users"])


@router.get("/me", response_model=UserPublic)
async def get_me(current_user: User = Depends(get_current_user)) -> UserPublic:
    return UserPublic.from_user(current_user)
