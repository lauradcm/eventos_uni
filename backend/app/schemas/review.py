"""DTOs de request/response para `/events/{id}/reviews` y `/reviews/*` — ver
api.md sección 7."""

from datetime import datetime

from pydantic import BaseModel, Field

from app.models.enums import EstadoResena


class CreateReviewRequest(BaseModel):
    calificacion: int = Field(ge=1, le=5)
    comentario: str | None = None


class UpdateReviewRequest(BaseModel):
    calificacion: int | None = Field(default=None, ge=1, le=5)
    comentario: str | None = None


class ReviewPublic(BaseModel):
    id: str
    usuario_id: str
    evento_id: str
    registration_id: str
    calificacion: int
    comentario: str | None
    estado: EstadoResena
    created_at: datetime
    updated_at: datetime

    # Datos del autor para mostrar en el listado — no están en database.md
    # (esa sección solo define la colección `reviews`), pero sin esto el
    # frontend no puede mostrar "quién" escribió cada reseña sin otro round
    # trip. Se completan solo en `list_reviews_for_event` (quedan None en el
    # resto de las respuestas, donde no hace falta).
    usuario_nombres: str | None = None
    usuario_apellidos: str | None = None

    @classmethod
    def from_review(cls, review, usuario=None) -> "ReviewPublic":
        return cls(
            id=str(review.id),
            usuario_id=str(review.usuario_id),
            evento_id=str(review.evento_id),
            registration_id=str(review.registration_id),
            calificacion=review.calificacion,
            comentario=review.comentario,
            estado=review.estado,
            created_at=review.created_at,
            updated_at=review.updated_at,
            usuario_nombres=usuario.nombres if usuario else None,
            usuario_apellidos=usuario.apellidos if usuario else None,
        )


class PaginatedReviews(BaseModel):
    items: list[ReviewPublic]
    page: int
    page_size: int
    total: int
