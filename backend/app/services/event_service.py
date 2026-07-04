"""Lógica de negocio de eventos — ver product.md CU-24 a CU-27, sección 7
reglas #3 (visibilidad) y #10 (institución debe estar aprobada para crear).

Decisiones no explícitas en las specs:
- Regla #10 se aplica literalmente a "crear" (`POST /events` y
  `POST /events/{id}/duplicate`, que también crea un documento nuevo) — no a
  editar/publicar/cancelar eventos que ya existían de cuando la institución
  sí estaba aprobada.
- `cancel_event` cancela todas las inscripciones activas del evento
  (`estado_inscripcion=cancelado`), resetea los contadores y notifica a cada
  inscrito (regla #11). `update_event` notifica también si cambia fecha/hora/
  ubicación de un evento ya visible (publicado/en_curso).
- El descubrimiento general (`list_events`/`list_events_map`) solo muestra
  `publicado`/`en_curso` — `borrador`/`finalizado`/`cancelado` no son
  "descubribles"; la agenda institucional (`list_agenda`) sí ve todos los
  estados, es una vista interna.
"""

from datetime import datetime

from beanie.operators import In

from app.core.exceptions import ConflictError, ForbiddenError, NotFoundError
from app.core.time import utcnow
from app.models.enums import (
    CategoriaEvento,
    EstadoAprobacion,
    EstadoEvento,
    Modalidad,
    ReferenciaTipo,
    TipoNotificacion,
    Visibilidad,
)
from app.models.event import Event
from app.models.institution import Institution
from app.models.registration import Registration
from app.models.user import User
from app.schemas.event import (
    CancelEventRequest,
    CreateEventRequest,
    EventMapItem,
    EventPublic,
    UpdateEventRequest,
)
from app.services import notification_service


def _sync_ubicacion_geo(event: Event) -> None:
    """Mantiene `event.ubicacion_geo` (GeoJSON) sincronizado con
    `event.ubicacion.coordenadas` — ver docstring de `models/event.py`."""
    coords = event.ubicacion.coordenadas
    if coords is None:
        event.ubicacion_geo = None
    else:
        event.ubicacion_geo = {"type": "Point", "coordinates": [coords.lng, coords.lat]}


async def _ensure_institution_approved(current_user: User) -> None:
    institution = await Institution.get(current_user.institucion_id)
    if institution is None or institution.estado_aprobacion != EstadoAprobacion.APROBADO:
        raise ForbiddenError(
            "Tu institución debe estar aprobada por el Super Admin para crear eventos.",
            code="INSTITUTION_NOT_APPROVED",
        )


async def _get_event_or_404(event_id: str) -> Event:
    event = await Event.get(event_id)
    if event is None:
        raise NotFoundError("Evento no encontrado.")
    return event


def _ensure_owns_event(current_user: User, event: Event) -> None:
    if event.institucion_id != current_user.institucion_id:
        raise ForbiddenError("No puedes gestionar eventos de otra institución.")


def _ensure_can_view(current_user: User, event: Event) -> None:
    is_owner_institution = event.institucion_id == current_user.institucion_id
    if event.visibilidad == Visibilidad.PRIVADO and not is_owner_institution:
        raise ForbiddenError("Este evento es privado para otra institución.")


async def create_event(current_user: User, data: CreateEventRequest) -> EventPublic:
    await _ensure_institution_approved(current_user)

    event = Event(
        institucion_id=current_user.institucion_id,
        creado_por=current_user.id,
        titulo=data.titulo,
        descripcion=data.descripcion,
        categoria=data.categoria,
        tags=data.tags,
        modalidad=data.modalidad,
        ubicacion=data.ubicacion.model_dump(),
        link_virtual=data.link_virtual,
        fecha_hora_inicio=data.fecha_hora_inicio,
        fecha_hora_fin=data.fecha_hora_fin,
        cupo_maximo=data.cupo_maximo,
        visibilidad=data.visibilidad,
        requiere_verificacion_documento=data.requiere_verificacion_documento,
        es_pagado=data.es_pagado,
        precio_simulado=data.precio_simulado,
        moneda=data.moneda,
        imagen_banner_url=data.imagen_banner_url,
        formulario_asistencia_campos=[c.model_dump() for c in data.formulario_asistencia_campos],
        estado=EstadoEvento.BORRADOR,
    )
    _sync_ubicacion_geo(event)
    await event.insert()
    return EventPublic.from_event(event)


async def get_event(current_user: User, event_id: str) -> EventPublic:
    event = await _get_event_or_404(event_id)
    _ensure_can_view(current_user, event)
    return EventPublic.from_event(event)


async def update_event(current_user: User, event_id: str, data: UpdateEventRequest) -> EventPublic:
    event = await _get_event_or_404(event_id)
    _ensure_owns_event(current_user, event)

    updates = data.model_dump(exclude_unset=True)
    reschedule_fields = {"fecha_hora_inicio", "fecha_hora_fin", "ubicacion"}
    changed_schedule = bool(reschedule_fields & set(updates.keys()))
    was_visible = event.estado in (EstadoEvento.PUBLICADO, EstadoEvento.EN_CURSO)

    for field, value in updates.items():
        if field == "ubicacion":
            event.ubicacion = data.ubicacion
        elif field == "formulario_asistencia_campos":
            event.formulario_asistencia_campos = [
                c.model_dump() for c in data.formulario_asistencia_campos
            ]
        else:
            setattr(event, field, value)

    _sync_ubicacion_geo(event)
    event.updated_at = utcnow()
    await event.save()

    # Regla #11 (product.md): notifica a los inscritos activos si cambia
    # fecha/lugar de un evento que ya estaba visible (publicado/en_curso).
    if changed_schedule and was_visible:
        registrations = await Registration.find(
            Registration.evento_id == event.id,
            Registration.activa == True,  # noqa: E712
        ).to_list()
        for registration in registrations:
            await notification_service.create_and_send(
                registration.usuario_id,
                TipoNotificacion.CAMBIO_EVENTO,
                "Cambió un evento en el que estás inscrito",
                f"'{event.titulo}' actualizó su fecha, hora o lugar. Revisa los nuevos detalles.",
                referencia_tipo=ReferenciaTipo.EVENTO,
                referencia_id=event.id,
            )

    return EventPublic.from_event(event)


async def publish_event(current_user: User, event_id: str) -> EventPublic:
    event = await _get_event_or_404(event_id)
    _ensure_owns_event(current_user, event)

    if event.estado != EstadoEvento.BORRADOR:
        raise ConflictError("Solo se puede publicar un evento en estado 'borrador'.")

    event.estado = EstadoEvento.PUBLICADO
    event.updated_at = utcnow()
    await event.save()
    return EventPublic.from_event(event)


async def cancel_event(current_user: User, event_id: str, data: CancelEventRequest) -> EventPublic:
    event = await _get_event_or_404(event_id)
    _ensure_owns_event(current_user, event)

    if event.estado == EstadoEvento.CANCELADO:
        raise ConflictError("El evento ya está cancelado.")

    affected_registrations = await Registration.find(
        Registration.evento_id == event.id,
        Registration.activa == True,  # noqa: E712
    ).to_list()

    await Registration.find(
        Registration.evento_id == event.id,
        Registration.activa == True,  # noqa: E712
    ).update(
        {
            "$set": {
                "estado_inscripcion": "cancelado",
                "activa": False,
                "fecha_cancelacion": utcnow(),
            }
        }
    )

    event.estado = EstadoEvento.CANCELADO
    event.motivo_cancelacion = data.motivo
    event.inscritos_actuales = 0
    event.en_espera_actual = 0
    event.updated_at = utcnow()
    await event.save()

    # Regla #11: notifica a todos los que tenían inscripción activa.
    for registration in affected_registrations:
        await notification_service.create_and_send(
            registration.usuario_id,
            TipoNotificacion.CANCELACION_EVENTO,
            "Se canceló un evento en el que estabas inscrito",
            f"'{event.titulo}' fue cancelado. Motivo: {data.motivo}",
            referencia_tipo=ReferenciaTipo.EVENTO,
            referencia_id=event.id,
        )

    return EventPublic.from_event(event)


async def duplicate_event(current_user: User, event_id: str) -> EventPublic:
    await _ensure_institution_approved(current_user)
    original = await _get_event_or_404(event_id)
    _ensure_owns_event(current_user, original)

    copy = Event(
        institucion_id=original.institucion_id,
        creado_por=current_user.id,
        titulo=f"{original.titulo} (copia)",
        descripcion=original.descripcion,
        categoria=original.categoria,
        tags=list(original.tags),
        modalidad=original.modalidad,
        ubicacion=original.ubicacion.model_dump(),
        link_virtual=original.link_virtual,
        fecha_hora_inicio=original.fecha_hora_inicio,
        fecha_hora_fin=original.fecha_hora_fin,
        cupo_maximo=original.cupo_maximo,
        visibilidad=original.visibilidad,
        requiere_verificacion_documento=original.requiere_verificacion_documento,
        es_pagado=original.es_pagado,
        precio_simulado=original.precio_simulado,
        moneda=original.moneda,
        imagen_banner_url=original.imagen_banner_url,
        formulario_asistencia_campos=[
            c.model_dump() for c in original.formulario_asistencia_campos
        ],
        estado=EstadoEvento.BORRADOR,
    )
    _sync_ubicacion_geo(copy)
    await copy.insert()
    return EventPublic.from_event(copy)


async def list_events(
    current_user: User,
    categoria: CategoriaEvento | None = None,
    ciudad: str | None = None,
    modalidad: Modalidad | None = None,
    es_pagado: bool | None = None,
    fecha_desde: datetime | None = None,
    fecha_hasta: datetime | None = None,
    q: str | None = None,
) -> list[EventPublic]:
    conditions: list = [
        In(Event.estado, [EstadoEvento.PUBLICADO, EstadoEvento.EN_CURSO]),
    ]
    if categoria is not None:
        conditions.append(Event.categoria == categoria)
    if modalidad is not None:
        conditions.append(Event.modalidad == modalidad)
    if es_pagado is not None:
        conditions.append(Event.es_pagado == es_pagado)
    if fecha_desde is not None:
        conditions.append(Event.fecha_hora_inicio >= fecha_desde)
    if fecha_hasta is not None:
        conditions.append(Event.fecha_hora_inicio <= fecha_hasta)
    if ciudad is not None:
        conditions.append({"ubicacion.ciudad": {"$regex": ciudad, "$options": "i"}})

    events = await Event.find(*conditions).sort(+Event.fecha_hora_inicio).to_list()

    events = [
        e
        for e in events
        if e.visibilidad == Visibilidad.PUBLICO or e.institucion_id == current_user.institucion_id
    ]

    if q:
        needle = q.lower()
        events = [
            e for e in events if needle in e.titulo.lower() or needle in e.descripcion.lower()
        ]

    return [EventPublic.from_event(e) for e in events]


async def list_events_map(
    current_user: User,
    ciudad: str | None = None,
    sw_lat: float | None = None,
    sw_lng: float | None = None,
    ne_lat: float | None = None,
    ne_lng: float | None = None,
) -> list[EventMapItem]:
    conditions: list = [
        In(Event.estado, [EstadoEvento.PUBLICADO, EstadoEvento.EN_CURSO]),
    ]
    if ciudad is not None:
        conditions.append({"ubicacion.ciudad": {"$regex": ciudad, "$options": "i"}})
    if None not in (sw_lat, sw_lng, ne_lat, ne_lng):
        conditions.append(
            {
                "ubicacion_geo": {
                    "$geoWithin": {"$box": [[sw_lng, sw_lat], [ne_lng, ne_lat]]},
                }
            }
        )

    events = await Event.find(*conditions).to_list()
    events = [
        e
        for e in events
        if e.visibilidad == Visibilidad.PUBLICO or e.institucion_id == current_user.institucion_id
    ]
    return [EventMapItem.from_event(e) for e in events]


async def list_agenda(current_user: User, estado: str | None = None) -> list[EventPublic]:
    conditions: list = [Event.institucion_id == current_user.institucion_id]
    if estado is not None:
        conditions.append(Event.estado == estado)

    events = await Event.find(*conditions).sort(-Event.fecha_hora_inicio).to_list()
    return [EventPublic.from_event(e) for e in events]
