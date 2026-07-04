"""DTOs para `/events/{id}/attendance-code/*` y las rutas de asistencia de
`/registrations/*` — ver api.md sección 6 y sección 5 (check-in-code,
mark-attendance)."""

from datetime import datetime

from pydantic import BaseModel, Field

from app.models.enums import EstadoAsistencia, MetodoValidacion


class AttendanceCodePublic(BaseModel):
    id: str
    evento_id: str
    codigo: str
    activado_por: str
    fecha_hora_inicio_validez: datetime
    fecha_hora_fin_validez: datetime
    activo: bool
    created_at: datetime
    updated_at: datetime

    @classmethod
    def from_code(cls, code) -> "AttendanceCodePublic":
        return cls(
            id=str(code.id),
            evento_id=str(code.evento_id),
            codigo=code.codigo,
            activado_por=str(code.activado_por),
            fecha_hora_inicio_validez=code.fecha_hora_inicio_validez,
            fecha_hora_fin_validez=code.fecha_hora_fin_validez,
            activo=code.activo,
            created_at=code.created_at,
            updated_at=code.updated_at,
        )


class ActivateAttendanceCodeRequest(BaseModel):
    # CU-29: "define ventana de validez (hora inicio/fin o duración en
    # minutos desde activación)". Se eligió duración en minutos desde ahora
    # por ser lo más simple de operar desde el panel (ver DESIGN.md 8:
    # "temporizador circular").
    duracion_minutos: int = Field(default=15, ge=1, le=240)


class RedeemAttendanceCodeRequest(BaseModel):
    codigo: str = Field(min_length=1)


class MarkAttendanceRequest(BaseModel):
    asistio: bool


class AttendeePublic(BaseModel):
    """Fila de `attendees.tsx` — registro + datos básicos del usuario."""

    registration_id: str
    usuario_id: str
    nombres: str
    apellidos: str
    correo: str
    estado_inscripcion: str
    estado_asistencia: EstadoAsistencia
    metodo_validacion: MetodoValidacion | None
    fecha_checkin: datetime | None
