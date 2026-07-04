"""Reportes de abuso — ver product.md CU-31, CU-42, CU-43, database.md
sección 12, api.md sección 10.

Acción real al resolver un reporte como `revisado_valido` (regla explícita
del usuario, no de las specs — api.md solo dice "aplica acción si
corresponde" sin detallar cuál):
- `resena` -> `review_service.hide_review_for_moderation` (oculta y
  recalcula el promedio del evento).
- `usuario` -> reutiliza `user_service.suspend_user` (Fase 2/Prompt 1).
- `institucion` -> reutiliza `institution_service.suspend` (Fase 2/Prompt 1).
- `evento`: no está especificado ningún efecto automático (ni en product.md
  ni en el pedido explícito del usuario), así que el reporte queda marcado
  `revisado_valido` sin acción automática — se señala acá en vez de
  improvisar una cancelación en silencio (regla #4 de CLAUDE.md).

Ambas suspensiones ya son idempotentes por diseño (si el usuario/institución
ya estaba suspendido, `suspend_user`/`institution_service.suspend` levantan
`ConflictError`) — se ignora ese caso puntual porque el objetivo real
(que quede suspendido) ya se cumple.
"""

from app.core.exceptions import ConflictError, NotFoundError
from app.models.abuse_report import AbuseReport
from app.models.enums import EstadoAbuseReport, TipoEntidadReportada
from app.models.user import User
from app.schemas.abuse_report import (
    AbuseReportPublic,
    CreateAbuseReportRequest,
    ResolveAbuseReportRequest,
)
from app.services import institution_service, review_service, user_service


async def create_report(current_user: User, data: CreateAbuseReportRequest) -> AbuseReportPublic:
    report = await AbuseReport(
        reportado_por=current_user.id,
        tipo_entidad_reportada=data.tipo_entidad_reportada,
        entidad_id=data.entidad_id,
        motivo=data.motivo,
    ).insert()
    return AbuseReportPublic.from_report(report)


async def list_pending() -> list[AbuseReportPublic]:
    reports = (
        await AbuseReport.find(AbuseReport.estado == EstadoAbuseReport.PENDIENTE)
        .sort(-AbuseReport.created_at)
        .to_list()
    )
    return [AbuseReportPublic.from_report(r) for r in reports]


async def resolve_report(
    current_user: User, report_id: str, data: ResolveAbuseReportRequest
) -> AbuseReportPublic:
    report = await AbuseReport.get(report_id)
    if report is None:
        raise NotFoundError("Reporte no encontrado.")
    if report.estado != EstadoAbuseReport.PENDIENTE:
        raise ConflictError("Este reporte ya fue revisado.")

    report.estado = (
        EstadoAbuseReport.REVISADO_VALIDO if data.valido else EstadoAbuseReport.REVISADO_INVALIDO
    )
    report.revisado_por = current_user.id
    await report.save()

    if data.valido:
        try:
            if report.tipo_entidad_reportada == TipoEntidadReportada.RESENA:
                await review_service.hide_review_for_moderation(str(report.entidad_id))
            elif report.tipo_entidad_reportada == TipoEntidadReportada.USUARIO:
                await user_service.suspend_user(current_user, str(report.entidad_id))
            elif report.tipo_entidad_reportada == TipoEntidadReportada.INSTITUCION:
                await institution_service.suspend(current_user, str(report.entidad_id))
        except ConflictError:
            # ya estaba oculta/suspendida — el objetivo de la acción ya se
            # cumplió, no hace falta que falle la resolución del reporte.
            pass

    return AbuseReportPublic.from_report(report)
