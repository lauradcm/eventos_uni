"""DTOs de request/response para `/institutions/*` — ver api.md sección 3."""

from datetime import datetime

from pydantic import BaseModel, Field

from app.core.validation import EmailField
from app.models.enums import EstadoActivo, EstadoAprobacion, PermisoStaff, TipoInstitucion
from app.schemas.user import UserPublic


class RegisterInstitutionRequest(BaseModel):
    nombre: str = Field(min_length=1)
    tipo_institucion: TipoInstitucion
    identificador_legal: str = Field(min_length=1)
    ciudad: str = Field(min_length=1)
    pais: str = Field(min_length=1)
    descripcion: str | None = None
    dominios_correo: list[str] = Field(min_length=1)

    admin_nombres: str = Field(min_length=1)
    admin_apellidos: str = Field(min_length=1)
    admin_correo: EmailField
    admin_password: str = Field(min_length=8)


class InstitutionPublic(BaseModel):
    """Vista pública — `GET /institutions/{id}` (api.md: "nombre, logo, descripción")."""

    id: str
    nombre: str
    logo_url: str | None
    descripcion: str | None


class InstitutionMe(BaseModel):
    """Vista completa para el propio admin — `GET /institutions/me` (ver nota en institutions.py:
    no está en api.md sección 3, se agregó porque ni la pantalla "en espera de aprobación" ni la
    de configuración pueden funcionar sin poder leer el estado/datos completos propios)."""

    id: str
    nombre: str
    tipo_institucion: TipoInstitucion
    identificador_legal: str
    ciudad: str
    pais: str
    descripcion: str | None
    logo_url: str | None
    dominios_correo: list[str]
    admin_contacto_id: str
    estado_aprobacion: EstadoAprobacion
    motivo_rechazo: str | None
    aprobado_por: str | None
    fecha_aprobacion: datetime | None
    estado: EstadoActivo
    created_at: datetime


class RegisterInstitutionResponse(BaseModel):
    institution: InstitutionMe
    admin: UserPublic


class UpdateInstitutionRequest(BaseModel):
    dominios_correo: list[str] | None = Field(default=None, min_length=1)
    logo_url: str | None = None
    descripcion: str | None = None


class CreateStaffRequest(BaseModel):
    nombres: str = Field(min_length=1)
    apellidos: str = Field(min_length=1)
    correo: EmailField
    password: str = Field(min_length=8)
    permisos: list[PermisoStaff] = Field(default_factory=list)


class UpdateStaffRequest(BaseModel):
    permisos: list[PermisoStaff] | None = None
    activo: bool | None = None


class RejectInstitutionRequest(BaseModel):
    motivo: str = Field(min_length=1)
