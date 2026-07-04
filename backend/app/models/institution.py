"""Documento Beanie `institutions` — ver DATABASE.md sección 3.

Reemplaza el placeholder minimalista de Fase 1 (solo tenía `nombre`,
`dominios_correo`, `estado_aprobacion`). Los documentos sembrados en Fase 1
con esa forma reducida se migran con `scripts/seed.py` (agrega los campos
nuevos requeridos vía update directo a la colección) antes de que este modelo
intente leerlos — ver ese script para el detalle de la migración.
"""

from datetime import datetime

from beanie import Document, PydanticObjectId
from pydantic import Field

from app.core.time import utcnow
from app.models.enums import EstadoActivo, EstadoAprobacion, TipoInstitucion


class Institution(Document):
    nombre: str
    tipo_institucion: TipoInstitucion
    identificador_legal: str
    ciudad: str
    pais: str
    descripcion: str | None = None
    logo_url: str | None = None
    dominios_correo: list[str] = Field(default_factory=list)
    admin_contacto_id: PydanticObjectId
    estado_aprobacion: EstadoAprobacion = EstadoAprobacion.PENDIENTE
    motivo_rechazo: str | None = None
    aprobado_por: PydanticObjectId | None = None
    fecha_aprobacion: datetime | None = None
    estado: EstadoActivo = EstadoActivo.ACTIVO
    created_at: datetime = Field(default_factory=utcnow)
    updated_at: datetime = Field(default_factory=utcnow)

    class Settings:
        name = "institutions"
        indexes = ["dominios_correo", "estado_aprobacion"]
