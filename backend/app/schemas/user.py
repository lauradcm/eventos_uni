"""DTOs de request/response para `users` — nunca incluir `password_hash`."""

from datetime import datetime

from pydantic import BaseModel, Field

from app.core.validation import EmailField
from app.models.enums import DocumentoVerificado, EstadoCuenta, Rol, TipoUsuario
from app.models.user import User


class UserPublic(BaseModel):
    id: str
    nombres: str
    apellidos: str
    correo: str
    tipo_usuario: TipoUsuario
    rol: Rol
    institucion_id: str | None
    permisos: list[str]
    correo_verificado: bool
    documento_verificado: DocumentoVerificado
    carrera: str | None
    ciclo_o_semestre: str | None
    foto_perfil_url: str | None
    estado_cuenta: EstadoCuenta
    expo_push_token: str | None
    created_at: datetime

    @classmethod
    def from_user(cls, user: User) -> "UserPublic":
        return cls(
            id=str(user.id),
            nombres=user.nombres,
            apellidos=user.apellidos,
            correo=user.correo,
            tipo_usuario=user.tipo_usuario,
            rol=user.rol,
            institucion_id=str(user.institucion_id) if user.institucion_id else None,
            permisos=user.permisos,
            correo_verificado=user.correo_verificado,
            documento_verificado=user.documento_verificado,
            carrera=user.carrera,
            ciclo_o_semestre=user.ciclo_o_semestre,
            foto_perfil_url=user.foto_perfil_url,
            estado_cuenta=user.estado_cuenta,
            expo_push_token=user.expo_push_token,
            created_at=user.created_at,
        )


class UpdateProfileRequest(BaseModel):
    """`PATCH /users/me` — api.md sección 2: "nombre, carrera, foto, push token, etc."."""

    nombres: str | None = Field(default=None, min_length=1)
    apellidos: str | None = Field(default=None, min_length=1)
    carrera: str | None = None
    ciclo_o_semestre: str | None = None
    foto_perfil_url: str | None = None
    expo_push_token: str | None = None


class ChangePasswordRequest(BaseModel):
    password_actual: str
    password_nueva: str = Field(min_length=8)


class CreateUserRequest(BaseModel):
    """`POST /users` — alta manual dentro de la institución (product.md CU-23).

    Solo `estudiante`/`docente`: `admin_institucion`/`staff_institucion` se
    crean vía `/institutions/me/staff` (Fase 2), no acá.
    """

    nombres: str = Field(min_length=1)
    apellidos: str = Field(min_length=1)
    correo: EmailField
    password: str = Field(min_length=8)
    rol: Rol = Rol.ESTUDIANTE
    carrera: str | None = None
    ciclo_o_semestre: str | None = None
