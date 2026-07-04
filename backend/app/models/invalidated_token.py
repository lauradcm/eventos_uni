"""Colección auxiliar para invalidar refresh tokens en `/auth/logout`.

No existe en DATABASE.md porque es un detalle de implementación de JWT, no una
entidad de negocio. Mecanismo: cada refresh token lleva un `jti` (UUID) único;
al hacer logout se guarda ese `jti` acá y `/auth/refresh` lo rechaza si aparece
en esta colección. TTL sobre `expira_en` (igual a la expiración original del
refresh token) para que Mongo limpie el registro solo cuando ya habría
expirado de todos modos — no crece sin límite.
"""

from datetime import datetime

from beanie import Document
from pydantic import Field
from pymongo import IndexModel

from app.core.time import utcnow


class InvalidatedToken(Document):
    jti: str
    expira_en: datetime
    created_at: datetime = Field(default_factory=utcnow)

    class Settings:
        name = "invalidated_tokens"
        indexes = [
            "jti",
            IndexModel("expira_en", expireAfterSeconds=0),
        ]
