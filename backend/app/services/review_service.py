"""Lógica de negocio de reseñas — ver product.md CU-12, sección 7 regla #8,
sección 8.4. Usa database.md sección 7 (`reviews`).

Recalculo de `calificacion_promedio`/`total_resenas`: se hace con una
agregación Mongo (`$avg`/`$sum` sobre las reseñas `estado=activo` de ese
evento) en vez de sumar/restar incrementalmente — así siempre es exacto
(no acumula error de redondeo ni se desincroniza si algo falla a mitad de
camino) y sigue siendo atómico porque el insert/update de la reseña y el
recalculo corren en la MISMA transacción Mongo (mismo patrón que
`registration_service`: `session.with_transaction(...)`, tomando el cliente
de `reviews_col.database.client` para que coincida con el que usó
`init_beanie`, no el cliente global de `app.db.client`).

Decisiones no explícitas en las specs:
- `DIAS_VENTANA_EDICION = 15` (product.md sección 8.4 dice "sugerido 15 días,
  configurable") — un solo lugar, no hardcodeado en más de un sitio.
- "Solo puede reseñar un usuario con estado_asistencia=asistio" (regla #8) se
  valida buscando CUALQUIER `Registration` de ese usuario/evento con
  `estado_asistencia=asistio` (sin importar `estado_inscripcion`, ya que
  asistir es un hecho pasado que no se deshace).
- `delete_review` del dueño hace soft-delete real (`estado=eliminado`).
  `oculto_por_moderacion` lo aplica `hide_review_for_moderation`, llamada
  desde `abuse_report_service.resolve_report` (Fase 11).
"""

from datetime import timedelta

from pymongo.errors import DuplicateKeyError

from app.core.exceptions import ConflictError, ForbiddenError, NotFoundError
from app.core.time import ensure_aware, utcnow
from app.models.enums import EstadoAsistencia, EstadoResena, Rol
from app.models.event import Event
from app.models.registration import Registration
from app.models.review import Review
from app.models.user import User
from app.schemas.review import (
    CreateReviewRequest,
    PaginatedReviews,
    ReviewPublic,
    UpdateReviewRequest,
)

DIAS_VENTANA_EDICION = 15


async def _recalculate_event_rating(evento_id, session=None) -> None:
    reviews_col = Review.get_motor_collection()
    events_col = Event.get_motor_collection()

    pipeline = [
        {"$match": {"evento_id": evento_id, "estado": EstadoResena.ACTIVO.value}},
        {"$group": {"_id": None, "promedio": {"$avg": "$calificacion"}, "total": {"$sum": 1}}},
    ]
    result = await reviews_col.aggregate(pipeline, session=session).to_list(length=1)
    promedio = round(result[0]["promedio"], 2) if result else 0.0
    total = result[0]["total"] if result else 0

    await events_col.update_one(
        {"_id": evento_id},
        {"$set": {"calificacion_promedio": promedio, "total_resenas": total}},
        session=session,
    )


async def create_review(
    current_user: User, event_id: str, data: CreateReviewRequest
) -> ReviewPublic:
    event = await Event.get(event_id)
    if event is None:
        raise NotFoundError("Evento no encontrado.")

    registration = await Registration.find_one(
        Registration.usuario_id == current_user.id,
        Registration.evento_id == event.id,
        Registration.estado_asistencia == EstadoAsistencia.ASISTIO,
    )
    if registration is None:
        raise ForbiddenError(
            "Solo puedes reseñar eventos a los que asististe.", code="ATTENDANCE_REQUIRED"
        )

    existing = await Review.find_one(
        Review.usuario_id == current_user.id, Review.evento_id == event.id
    )
    if existing is not None:
        raise ConflictError("Ya reseñaste este evento.", code="ALREADY_REVIEWED")

    reviews_col = Review.get_motor_collection()
    client = reviews_col.database.client
    outcome: dict = {}

    async def _txn(session):
        now = utcnow()
        doc = {
            "usuario_id": current_user.id,
            "evento_id": event.id,
            "registration_id": registration.id,
            "calificacion": data.calificacion,
            "comentario": data.comentario,
            "estado": EstadoResena.ACTIVO.value,
            "created_at": now,
            "updated_at": now,
        }
        insert_result = await reviews_col.insert_one(doc, session=session)
        outcome["id"] = insert_result.inserted_id
        await _recalculate_event_rating(event.id, session=session)

    async with await client.start_session() as session:
        try:
            await session.with_transaction(_txn)
        except DuplicateKeyError as exc:
            raise ConflictError("Ya reseñaste este evento.", code="ALREADY_REVIEWED") from exc

    review = await Review.get(outcome["id"])
    return ReviewPublic.from_review(review)


async def update_review(
    current_user: User, review_id: str, data: UpdateReviewRequest
) -> ReviewPublic:
    review = await Review.get(review_id)
    if review is None:
        raise NotFoundError("Reseña no encontrada.")
    if review.usuario_id != current_user.id:
        raise ForbiddenError("No puedes editar la reseña de otro usuario.")

    limite = ensure_aware(review.created_at) + timedelta(days=DIAS_VENTANA_EDICION)
    if utcnow() > limite:
        raise ConflictError(
            f"Ya pasó la ventana de {DIAS_VENTANA_EDICION} días para editar esta reseña.",
            code="EDIT_WINDOW_EXPIRED",
        )

    if data.calificacion is not None:
        review.calificacion = data.calificacion
    if data.comentario is not None:
        review.comentario = data.comentario
    review.updated_at = utcnow()
    await review.save()

    await _recalculate_event_rating(review.evento_id)
    return ReviewPublic.from_review(review)


async def list_reviews_for_event(
    event_id: str, page: int = 1, page_size: int = 20
) -> PaginatedReviews:
    event = await Event.get(event_id)
    if event is None:
        raise NotFoundError("Evento no encontrado.")

    query = Review.find(Review.evento_id == event.id, Review.estado == EstadoResena.ACTIVO)
    total = await query.count()
    reviews = (
        await query.sort(-Review.created_at).skip((page - 1) * page_size).limit(page_size).to_list()
    )

    usuario_ids = [r.usuario_id for r in reviews]
    autores = await User.find({"_id": {"$in": usuario_ids}}).to_list()
    usuarios = {u.id: u for u in autores}
    items = [ReviewPublic.from_review(r, usuarios.get(r.usuario_id)) for r in reviews]

    return PaginatedReviews(items=items, page=page, page_size=page_size, total=total)


async def hide_review_for_moderation(review_id: str) -> None:
    """Usado por `abuse_report_service.resolve_report` cuando un reporte de
    reseña se marca `revisado_valido` — distinto de `delete_review` (que es
    borrado por el propio dueño o super_admin): esto es específicamente la
    acción de moderación de un reporte de abuso."""
    review = await Review.get(review_id)
    if review is None:
        raise NotFoundError("Reseña no encontrada.")

    review.estado = EstadoResena.OCULTO_POR_MODERACION
    review.updated_at = utcnow()
    await review.save()

    await _recalculate_event_rating(review.evento_id)


async def delete_review(current_user: User, review_id: str) -> None:
    review = await Review.get(review_id)
    if review is None:
        raise NotFoundError("Reseña no encontrada.")
    if review.usuario_id != current_user.id and current_user.rol != Rol.SUPER_ADMIN:
        raise ForbiddenError("No puedes eliminar la reseña de otro usuario.")

    review.estado = EstadoResena.ELIMINADO
    review.updated_at = utcnow()
    await review.save()

    await _recalculate_event_rating(review.evento_id)
