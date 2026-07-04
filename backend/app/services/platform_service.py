"""Métricas globales de plataforma — ver product.md CU-42, api.md sección 11
(`GET /platform/metrics`)."""

from beanie.operators import In

from app.models.enums import EstadoAprobacion, EstadoCuenta, EstadoEvento
from app.models.event import Event
from app.models.institution import Institution
from app.models.registration import Registration
from app.models.user import User
from app.schemas.report import PlatformMetrics


async def get_platform_metrics() -> PlatformMetrics:
    instituciones_activas = await Institution.find(
        Institution.estado_aprobacion == EstadoAprobacion.APROBADO
    ).count()
    instituciones_pendientes = await Institution.find(
        Institution.estado_aprobacion == EstadoAprobacion.PENDIENTE
    ).count()
    eventos_totales = await Event.find_all().count()
    eventos_publicados = await Event.find(
        In(Event.estado, [EstadoEvento.PUBLICADO, EstadoEvento.EN_CURSO])
    ).count()
    usuarios_activos = await User.find(User.estado_cuenta == EstadoCuenta.ACTIVO).count()
    usuarios_totales = await User.find_all().count()
    inscripciones_totales = await Registration.find(
        Registration.activa == True  # noqa: E712
    ).count()

    return PlatformMetrics(
        instituciones_activas=instituciones_activas,
        instituciones_pendientes=instituciones_pendientes,
        eventos_totales=eventos_totales,
        eventos_publicados=eventos_publicados,
        usuarios_activos=usuarios_activos,
        usuarios_totales=usuarios_totales,
        inscripciones_totales=inscripciones_totales,
    )
