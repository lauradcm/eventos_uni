"""DTOs para `/abuse-reports` — ver api.md sección 10."""

from datetime import datetime

from pydantic import BaseModel

from app.models.enums import EstadoAbuseReport, TipoEntidadReportada


class CreateAbuseReportRequest(BaseModel):
    tipo_entidad_reportada: TipoEntidadReportada
    entidad_id: str
    motivo: str


class ResolveAbuseReportRequest(BaseModel):
    # true -> revisado_valido (se aplica la acción real correspondiente);
    # false -> revisado_invalido (no se aplica ninguna acción).
    valido: bool


class AbuseReportPublic(BaseModel):
    id: str
    reportado_por: str
    tipo_entidad_reportada: TipoEntidadReportada
    entidad_id: str
    motivo: str
    estado: EstadoAbuseReport
    revisado_por: str | None
    created_at: datetime
    updated_at: datetime

    @classmethod
    def from_report(cls, report) -> "AbuseReportPublic":
        return cls(
            id=str(report.id),
            reportado_por=str(report.reportado_por),
            tipo_entidad_reportada=report.tipo_entidad_reportada,
            entidad_id=str(report.entidad_id),
            motivo=report.motivo,
            estado=report.estado,
            revisado_por=str(report.revisado_por) if report.revisado_por else None,
            created_at=report.created_at,
            updated_at=report.updated_at,
        )
