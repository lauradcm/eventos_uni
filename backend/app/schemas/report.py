"""DTO de `GET /events/{id}/report` — ver api.md sección 4, product.md CU-31."""

from pydantic import BaseModel


class InscripcionesPorFecha(BaseModel):
    fecha: str
    cantidad: int


class EventReport(BaseModel):
    evento_id: str
    titulo: str
    confirmados: int
    asistieron: int
    no_asistieron: int
    show_up_rate: float
    calificacion_promedio: float
    total_resenas: int
    inscripciones_por_fecha: list[InscripcionesPorFecha]


class PlatformMetrics(BaseModel):
    instituciones_activas: int
    instituciones_pendientes: int
    eventos_totales: int
    eventos_publicados: int
    usuarios_activos: int
    usuarios_totales: int
    inscripciones_totales: int
