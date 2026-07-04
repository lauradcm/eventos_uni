"""Documento Beanie `attendance_codes` — ver DATABASE.md sección 6.

`AttendanceRedeemAttempt` NO está en database.md: es una colección auxiliar
para el rate limiting del canje (ver `attendance_service.redeem_code`), mismo
patrón de TTL ya usado en `verification_code.py`/`invalidated_token.py`
(`expira_en` + `expireAfterSeconds=0` — Mongo borra el documento solo cuando
ya no importa, sin crecer sin límite).
"""

from datetime import datetime

from beanie import Document, PydanticObjectId
from pydantic import Field
from pymongo import IndexModel

from app.core.time import utcnow


class AttendanceCode(Document):
    evento_id: PydanticObjectId
    codigo: str
    activado_por: PydanticObjectId
    fecha_hora_inicio_validez: datetime
    fecha_hora_fin_validez: datetime
    activo: bool = True
    created_at: datetime = Field(default_factory=utcnow)
    updated_at: datetime = Field(default_factory=utcnow)

    class Settings:
        name = "attendance_codes"
        indexes = ["evento_id", "activo"]


class AttendanceRedeemAttempt(Document):
    """Un documento por intento FALLIDO de canje. `redeem_code` cuenta cuántos
    hay para (usuario_id, evento_id) en la ventana de rate limit antes de
    aceptar un nuevo intento — ver constantes en `attendance_service.py`."""

    usuario_id: PydanticObjectId
    evento_id: PydanticObjectId
    expira_en: datetime
    created_at: datetime = Field(default_factory=utcnow)

    class Settings:
        name = "attendance_redeem_attempts"
        indexes = [
            "usuario_id",
            IndexModel("expira_en", expireAfterSeconds=0),
        ]
