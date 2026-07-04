"""Lógica de negocio de `/users/*` — perfil propio (CU-14) y gestión de
usuarios dentro de una institución (CU-23), ver api.md sección 2.

Decisiones tomadas que no estaban explícitas en las specs:
- `POST /users` solo admite `rol=estudiante|docente` — dar de alta
  `admin_institucion`/`staff_institucion` es responsabilidad de
  `/institutions/me/staff` (Fase 2), no de este endpoint.
- Los usuarios creados manualmente quedan `correo_verificado=True` de una
  (la institución los está dando de alta directamente, no hay autoregistro
  que verificar) y `documento_verificado=pendiente` (mismo estado que un
  autoregistro universitario).
- `DELETE /users/me` es soft-delete puro (`estado_cuenta=eliminado`, regla
  #12 de product.md): no se revoca el refresh token activo explícitamente,
  pero `get_current_user` ya rechaza cualquier request de una cuenta que no
  esté `activo`, así que el efecto práctico es el mismo sin necesitar tocar
  la colección de tokens invalidados.
"""

from app.core.exceptions import (
    ConflictError,
    ForbiddenError,
    NotFoundError,
    UnauthorizedError,
    ValidationAppError,
)
from app.core.security import hash_password, verify_password
from app.core.time import utcnow
from app.models.enums import EstadoCuenta, Rol, TipoUsuario
from app.models.user import User
from app.schemas.user import (
    ChangePasswordRequest,
    CreateUserRequest,
    UpdateProfileRequest,
    UserPublic,
)

_ALLOWED_MANUAL_ROLES = {Rol.ESTUDIANTE, Rol.DOCENTE}


async def update_profile(current_user: User, data: UpdateProfileRequest) -> UserPublic:
    updates = data.model_dump(exclude_unset=True)
    for field, value in updates.items():
        setattr(current_user, field, value)
    current_user.updated_at = utcnow()
    await current_user.save()
    return UserPublic.from_user(current_user)


async def change_password(current_user: User, data: ChangePasswordRequest):
    if not verify_password(data.password_actual, current_user.password_hash):
        raise UnauthorizedError("La contraseña actual es incorrecta.", code="INVALID_CREDENTIALS")

    current_user.password_hash = hash_password(data.password_nueva)
    current_user.updated_at = utcnow()
    await current_user.save()


async def delete_account(current_user: User):
    current_user.estado_cuenta = EstadoCuenta.ELIMINADO
    current_user.updated_at = utcnow()
    await current_user.save()


async def create_user(current_user: User, data: CreateUserRequest) -> UserPublic:
    if data.rol not in _ALLOWED_MANUAL_ROLES:
        raise ValidationAppError(
            "Solo se puede dar de alta manual a estudiantes o docentes.", code="ROL_NO_PERMITIDO"
        )

    correo = data.correo.lower()
    if await User.find_one(User.correo == correo):
        raise ConflictError("Ya existe una cuenta con este correo.", code="EMAIL_ALREADY_EXISTS")

    user = await User(
        nombres=data.nombres,
        apellidos=data.apellidos,
        correo=correo,
        password_hash=hash_password(data.password),
        tipo_usuario=TipoUsuario.UNIVERSITARIO,
        rol=data.rol,
        institucion_id=current_user.institucion_id,
        carrera=data.carrera,
        ciclo_o_semestre=data.ciclo_o_semestre,
        correo_verificado=True,
        creado_por=current_user.id,
    ).insert()

    return UserPublic.from_user(user)


async def list_users(
    current_user: User,
    rol: Rol | None = None,
    estado_cuenta: EstadoCuenta | None = None,
    q: str | None = None,
) -> list[UserPublic]:
    conditions = [User.institucion_id == current_user.institucion_id]
    if rol is not None:
        conditions.append(User.rol == rol)
    if estado_cuenta is not None:
        conditions.append(User.estado_cuenta == estado_cuenta)

    users = await User.find(*conditions).to_list()

    if q:
        needle = q.lower()
        users = [
            u
            for u in users
            if needle in u.nombres.lower()
            or needle in u.apellidos.lower()
            or needle in u.correo.lower()
        ]

    return [UserPublic.from_user(u) for u in users]


async def suspend_user(current_user: User, user_id: str) -> UserPublic:
    user = await User.get(user_id)
    if user is None:
        raise NotFoundError("Usuario no encontrado.")

    same_institution = user.institucion_id == current_user.institucion_id
    if current_user.rol == Rol.ADMIN_INSTITUCION and not same_institution:
        raise ForbiddenError("No puedes suspender usuarios de otra institución.")

    user.estado_cuenta = EstadoCuenta.SUSPENDIDO
    user.updated_at = utcnow()
    await user.save()
    return UserPublic.from_user(user)
