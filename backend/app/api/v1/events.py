"""Endpoints `/events` — ver api.md sección 4.

`GET /events/{id}/attendees` y `GET /events/{id}/report` de api.md sección 4
NO están implementados acá a propósito: dependen de asistencia (Fase 7,
`estado_asistencia`/códigos) y de reportes, ninguno de los cuales existe
todavía. Se implementan cuando llegue esa fase.
"""

from datetime import datetime

from fastapi import APIRouter, Depends, Query, status

from app.dependencies.auth import get_current_user, require_institution_staff
from app.models.enums import CategoriaEvento, EstadoEvento, Modalidad, PermisoStaff
from app.models.user import User
from app.schemas.event import (
    CancelEventRequest,
    CreateEventRequest,
    EventMapItem,
    EventPublic,
    UpdateEventRequest,
)
from app.schemas.registration import CreateRegistrationRequest, RegistrationPublic
from app.services import event_service, registration_service

router = APIRouter(prefix="/events", tags=["events"])


@router.post("", response_model=EventPublic, status_code=status.HTTP_201_CREATED)
async def create_event(
    data: CreateEventRequest,
    current_user: User = Depends(require_institution_staff(PermisoStaff.CREAR_EVENTOS)),
) -> EventPublic:
    return await event_service.create_event(current_user, data)


@router.get("/map", response_model=list[EventMapItem])
async def list_events_map(
    ciudad: str | None = Query(default=None),
    sw_lat: float | None = Query(default=None),
    sw_lng: float | None = Query(default=None),
    ne_lat: float | None = Query(default=None),
    ne_lng: float | None = Query(default=None),
    current_user: User = Depends(get_current_user),
) -> list[EventMapItem]:
    return await event_service.list_events_map(
        current_user, ciudad=ciudad, sw_lat=sw_lat, sw_lng=sw_lng, ne_lat=ne_lat, ne_lng=ne_lng
    )


@router.get("/mine/agenda", response_model=list[EventPublic])
async def get_agenda(
    estado: EstadoEvento | None = Query(default=None),
    current_user: User = Depends(require_institution_staff()),
) -> list[EventPublic]:
    return await event_service.list_agenda(current_user, estado=estado)


@router.get("", response_model=list[EventPublic])
async def list_events(
    categoria: CategoriaEvento | None = Query(default=None),
    ciudad: str | None = Query(default=None),
    modalidad: Modalidad | None = Query(default=None),
    es_pagado: bool | None = Query(default=None),
    fecha_desde: datetime | None = Query(default=None),
    fecha_hasta: datetime | None = Query(default=None),
    q: str | None = Query(default=None),
    current_user: User = Depends(get_current_user),
) -> list[EventPublic]:
    return await event_service.list_events(
        current_user,
        categoria=categoria,
        ciudad=ciudad,
        modalidad=modalidad,
        es_pagado=es_pagado,
        fecha_desde=fecha_desde,
        fecha_hasta=fecha_hasta,
        q=q,
    )


@router.get("/{event_id}", response_model=EventPublic)
async def get_event(event_id: str, current_user: User = Depends(get_current_user)) -> EventPublic:
    return await event_service.get_event(current_user, event_id)


@router.patch("/{event_id}", response_model=EventPublic)
async def update_event(
    event_id: str,
    data: UpdateEventRequest,
    current_user: User = Depends(require_institution_staff(PermisoStaff.CREAR_EVENTOS)),
) -> EventPublic:
    return await event_service.update_event(current_user, event_id, data)


@router.patch("/{event_id}/publish", response_model=EventPublic)
async def publish_event(
    event_id: str,
    current_user: User = Depends(require_institution_staff()),
) -> EventPublic:
    return await event_service.publish_event(current_user, event_id)


@router.patch("/{event_id}/cancel", response_model=EventPublic)
async def cancel_event(
    event_id: str,
    data: CancelEventRequest,
    current_user: User = Depends(require_institution_staff()),
) -> EventPublic:
    return await event_service.cancel_event(current_user, event_id, data)


@router.post(
    "/{event_id}/duplicate", response_model=EventPublic, status_code=status.HTTP_201_CREATED
)
async def duplicate_event(
    event_id: str,
    current_user: User = Depends(require_institution_staff()),
) -> EventPublic:
    return await event_service.duplicate_event(current_user, event_id)


@router.post(
    "/{event_id}/register", response_model=RegistrationPublic, status_code=status.HTTP_201_CREATED
)
async def register_to_event(
    event_id: str,
    data: CreateRegistrationRequest,
    current_user: User = Depends(get_current_user),
) -> RegistrationPublic:
    return await registration_service.register_to_event(current_user, event_id, data)
