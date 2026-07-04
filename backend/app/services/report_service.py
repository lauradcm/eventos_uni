"""Reportes de evento — ver product.md CU-31, api.md sección 4
(`GET /events/{id}/report`).

Decisión no explícita en las specs: api.md solo documenta un reporte POR
EVENTO, no un endpoint de reporte agregado por institución (CU-31 menciona
"evento e institución" pero api.md no lista una ruta separada para esto
último). Para no inventar un endpoint no documentado (regla #4 de
CLAUDE.md), el "reporte de institución" del frontend se arma agregando del
lado del cliente los reportes de cada evento de `GET /events/mine/agenda`
+ `GET /events/{id}/report` — no hay una ruta nueva de backend para eso.
"""

from app.core.exceptions import ForbiddenError, NotFoundError
from app.models.enums import EstadoAsistencia, EstadoInscripcion
from app.models.event import Event
from app.models.registration import Registration
from app.models.user import User
from app.schemas.report import EventReport, InscripcionesPorFecha


async def get_event_report(current_user: User, event_id: str) -> EventReport:
    event = await Event.get(event_id)
    if event is None:
        raise NotFoundError("Evento no encontrado.")
    if event.institucion_id != current_user.institucion_id:
        raise ForbiddenError("No puedes ver el reporte de eventos de otra institución.")

    registrations_col = Registration.get_motor_collection()

    confirmados = await Registration.find(
        Registration.evento_id == event.id,
        Registration.estado_inscripcion == EstadoInscripcion.CONFIRMADO,
    ).count()
    asistieron = await Registration.find(
        Registration.evento_id == event.id,
        Registration.estado_asistencia == EstadoAsistencia.ASISTIO,
    ).count()
    no_asistieron = await Registration.find(
        Registration.evento_id == event.id,
        Registration.estado_asistencia == EstadoAsistencia.NO_ASISTIO,
    ).count()
    show_up_rate = round(asistieron / confirmados, 4) if confirmados else 0.0

    pipeline = [
        {"$match": {"evento_id": event.id}},
        {
            "$group": {
                "_id": {"$dateToString": {"format": "%Y-%m-%d", "date": "$fecha_registro"}},
                "cantidad": {"$sum": 1},
            }
        },
        {"$sort": {"_id": 1}},
    ]
    rows = await registrations_col.aggregate(pipeline).to_list(length=None)
    inscripciones_por_fecha = [
        InscripcionesPorFecha(fecha=row["_id"], cantidad=row["cantidad"]) for row in rows
    ]

    return EventReport(
        evento_id=str(event.id),
        titulo=event.titulo,
        confirmados=confirmados,
        asistieron=asistieron,
        no_asistieron=no_asistieron,
        show_up_rate=show_up_rate,
        calificacion_promedio=event.calificacion_promedio,
        total_resenas=event.total_resenas,
        inscripciones_por_fecha=inscripciones_por_fecha,
    )
