"""Documento Beanie `notifications` — ver DATABASE.md sección 10."""

from datetime import datetime

from beanie import Document, PydanticObjectId
from pydantic import Field

from app.core.time import utcnow
from app.models.enums import ReferenciaTipo, TipoNotificacion


class Notification(Document):
    usuario_id: PydanticObjectId
    tipo: TipoNotificacion
    titulo: str
    mensaje: str
    referencia_tipo: ReferenciaTipo | None = None
    referencia_id: PydanticObjectId | None = None
    leido: bool = False
    enviado_push: bool = False
    created_at: datetime = Field(default_factory=utcnow)

    class Settings:
        name = "notifications"
        indexes = ["usuario_id", "leido"]
