"""Documento Beanie `users` — ver DATABASE.md sección 2."""

from datetime import datetime

from beanie import Document, Indexed, PydanticObjectId
from pydantic import Field

from app.core.time import utcnow
from app.models.enums import DocumentoVerificado, EstadoCuenta, Rol, TipoUsuario


class User(Document):
    nombres: str
    apellidos: str
    correo: Indexed(str, unique=True)
    password_hash: str
    tipo_usuario: TipoUsuario
    rol: Rol
    institucion_id: PydanticObjectId | None = None
    permisos: list[str] = Field(default_factory=list)
    correo_verificado: bool = False
    documento_verificado: DocumentoVerificado = DocumentoVerificado.NO_APLICA
    carrera: str | None = None
    ciclo_o_semestre: str | None = None
    foto_perfil_url: str | None = None
    expo_push_token: str | None = None
    estado_cuenta: EstadoCuenta = EstadoCuenta.ACTIVO
    creado_por: PydanticObjectId | None = None
    created_at: datetime = Field(default_factory=utcnow)
    updated_at: datetime = Field(default_factory=utcnow)

    class Settings:
        name = "users"
        indexes = ["institucion_id", "rol"]
