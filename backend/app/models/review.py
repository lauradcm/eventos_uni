"""Documento Beanie `reviews` — ver DATABASE.md sección 7.

A diferencia de `registrations`, acá el índice único compuesto
`(usuario_id, evento_id)` es un unique simple normal (no parcial): una reseña
por usuario por evento es una restricción permanente — no existe el concepto
de "cancelar una reseña y volver a crear otra" (`delete_review` hace
soft-delete vía `estado`, pero el documento sigue existiendo con ese mismo
par usuario/evento, así que un unique simple es correcto acá).
"""

from datetime import datetime

from beanie import Document, PydanticObjectId
from pydantic import Field
from pymongo import IndexModel

from app.core.time import utcnow
from app.models.enums import EstadoResena


class Review(Document):
    usuario_id: PydanticObjectId
    evento_id: PydanticObjectId
    registration_id: PydanticObjectId
    calificacion: int = Field(ge=1, le=5)
    comentario: str | None = None
    estado: EstadoResena = EstadoResena.ACTIVO
    created_at: datetime = Field(default_factory=utcnow)
    updated_at: datetime = Field(default_factory=utcnow)

    class Settings:
        name = "reviews"
        indexes = [
            IndexModel([("usuario_id", 1), ("evento_id", 1)], unique=True),
            "evento_id",
        ]
