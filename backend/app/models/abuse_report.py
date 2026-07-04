"""Documento Beanie `abuse_reports` — ver DATABASE.md sección 12, product.md
CU-31, CU-42, CU-43."""

from datetime import datetime

from beanie import Document, PydanticObjectId
from pydantic import Field

from app.core.time import utcnow
from app.models.enums import EstadoAbuseReport, TipoEntidadReportada


class AbuseReport(Document):
    reportado_por: PydanticObjectId
    tipo_entidad_reportada: TipoEntidadReportada
    entidad_id: PydanticObjectId
    motivo: str
    estado: EstadoAbuseReport = EstadoAbuseReport.PENDIENTE
    revisado_por: PydanticObjectId | None = None
    created_at: datetime = Field(default_factory=utcnow)
    updated_at: datetime = Field(default_factory=utcnow)

    class Settings:
        name = "abuse_reports"
        indexes = ["estado", "tipo_entidad_reportada"]
