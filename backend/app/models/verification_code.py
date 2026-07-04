"""Documento Beanie `verification_codes` (OTP) — ver DATABASE.md sección 8."""

from datetime import datetime

from beanie import Document, PydanticObjectId
from pydantic import Field
from pymongo import IndexModel

from app.core.time import utcnow
from app.models.enums import TipoVerificationCode


class VerificationCode(Document):
    usuario_id: PydanticObjectId | None = None
    correo: str
    codigo: str
    tipo: TipoVerificationCode
    expira_en: datetime
    usado: bool = False
    intentos: int = 0
    created_at: datetime = Field(default_factory=utcnow)

    class Settings:
        name = "verification_codes"
        indexes = [
            "correo",
            # TTL: Mongo borra el documento automáticamente al pasar `expira_en`.
            # Único caso de borrado físico permitido (DATABASE.md sección 8).
            IndexModel("expira_en", expireAfterSeconds=0),
        ]
