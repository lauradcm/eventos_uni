"""DTOs de request/response para `/events/{id}/register` y `/registrations/*`
— ver api.md sección 5."""

from datetime import datetime

from pydantic import BaseModel, Field

from app.models.enums import EstadoAsistencia, EstadoInscripcion, MetodoValidacion


class RespuestaFormularioSchema(BaseModel):
    campo: str
    valor: str


class CreateRegistrationRequest(BaseModel):
    respuestas_formulario: list[RespuestaFormularioSchema] = Field(default_factory=list)


class RegistrationPublic(BaseModel):
    id: str
    usuario_id: str
    evento_id: str
    estado_inscripcion: EstadoInscripcion
    estado_asistencia: EstadoAsistencia
    metodo_validacion: MetodoValidacion | None
    validado_por: str | None
    fecha_checkin: datetime | None
    respuestas_formulario: list[RespuestaFormularioSchema]
    requiere_pago: bool
    pago_id: str | None
    fecha_registro: datetime
    fecha_cancelacion: datetime | None
    created_at: datetime
    updated_at: datetime

    @classmethod
    def from_registration(cls, registration) -> "RegistrationPublic":
        return cls(
            id=str(registration.id),
            usuario_id=str(registration.usuario_id),
            evento_id=str(registration.evento_id),
            estado_inscripcion=registration.estado_inscripcion,
            estado_asistencia=registration.estado_asistencia,
            metodo_validacion=registration.metodo_validacion,
            validado_por=str(registration.validado_por) if registration.validado_por else None,
            fecha_checkin=registration.fecha_checkin,
            respuestas_formulario=[
                RespuestaFormularioSchema(**r.model_dump())
                for r in registration.respuestas_formulario
            ],
            requiere_pago=registration.requiere_pago,
            pago_id=str(registration.pago_id) if registration.pago_id else None,
            fecha_registro=registration.fecha_registro,
            fecha_cancelacion=registration.fecha_cancelacion,
            created_at=registration.created_at,
            updated_at=registration.updated_at,
        )
