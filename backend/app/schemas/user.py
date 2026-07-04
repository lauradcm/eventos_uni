"""DTOs de salida para `users` — nunca incluir `password_hash`."""

from datetime import datetime

from pydantic import BaseModel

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
            created_at=user.created_at,
        )
