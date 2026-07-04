"""Dependencias de autenticación/autorización de FastAPI."""

from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jose import JWTError

from app.core.exceptions import ForbiddenError, UnauthorizedError
from app.core.security import decode_token
from app.models.enums import EstadoCuenta, PermisoStaff, Rol
from app.models.user import User

_bearer_scheme = HTTPBearer(auto_error=False)


async def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(_bearer_scheme),
) -> User:
    if credentials is None:
        raise UnauthorizedError("Falta el header Authorization: Bearer <token>.")

    try:
        payload = decode_token(credentials.credentials, expected_type="access")
    except JWTError as exc:
        raise UnauthorizedError("Access token inválido o expirado.") from exc

    user = await User.get(payload["sub"])
    if user is None or user.estado_cuenta != EstadoCuenta.ACTIVO:
        raise UnauthorizedError("Usuario no encontrado o cuenta no activa.")

    return user


def require_role(*roles: Rol):
    """Dependencia reutilizable: exige que `current_user.rol` esté en `roles`."""

    async def _dependency(current_user: User = Depends(get_current_user)) -> User:
        if current_user.rol not in roles:
            raise ForbiddenError("No tienes permiso para realizar esta acción.")
        return current_user

    return _dependency


def require_institution_staff(permission: PermisoStaff | None = None):
    """Exige `admin_institucion` (todos los permisos implícitos) o
    `staff_institucion` con `permission` en su arreglo `permisos` (si se pide
    uno). Ver api.md "Notas transversales": los endpoints de institución
    validan tanto el rol como el arreglo `permisos` del staff.
    """

    async def _dependency(current_user: User = Depends(get_current_user)) -> User:
        if current_user.rol == Rol.ADMIN_INSTITUCION:
            return current_user
        if current_user.rol == Rol.STAFF_INSTITUCION and (
            permission is None or permission.value in current_user.permisos
        ):
            return current_user
        raise ForbiddenError("No tienes permiso para realizar esta acción.")

    return _dependency
