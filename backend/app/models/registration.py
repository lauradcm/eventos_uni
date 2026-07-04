"""Documento Beanie `registrations` — ver DATABASE.md sección 5.

El índice único compuesto `(usuario_id, evento_id)` es **parcial**
(`partialFilterExpression`, solo aplica cuando `activa=true`) en vez de un
unique simple: database.md aclara la intención exacta ("un usuario solo
puede tener una inscripción **activa** por evento"), y un unique simple
bloquearía para siempre volver a registrarse después de cancelar (no se
puede insertar un segundo documento con el mismo par una vez que existe uno,
sin importar su estado).

`activa` es un campo derivado, no está en database.md: MongoDB solo permite
expresiones de **igualdad** (además de `$exists`/`$gt`/`$gte`/`$lt`/`$lte`/
`$type`) dentro de `partialFilterExpression` — `$ne`/`$in`/`$or` no están
soportados ahí (Mongo devuelve `CannotCreateIndex` si se usan). Por eso no se
puede filtrar directamente por `estado_inscripcion != cancelado`; en cambio,
`registration_service` mantiene `activa=True` mientras `estado_inscripcion`
sea `confirmado`/`en_espera`, y lo pone en `False` al cancelar, y el índice
parcial filtra por `{"activa": True}` (igualdad, sí soportada).
"""

from datetime import datetime

from beanie import Document, PydanticObjectId
from pydantic import BaseModel, Field
from pymongo import IndexModel

from app.core.time import utcnow
from app.models.enums import EstadoAsistencia, EstadoInscripcion, MetodoValidacion


class RespuestaFormulario(BaseModel):
    campo: str
    valor: str


class Registration(Document):
    usuario_id: PydanticObjectId
    evento_id: PydanticObjectId
    estado_inscripcion: EstadoInscripcion
    estado_asistencia: EstadoAsistencia = EstadoAsistencia.PENDIENTE
    metodo_validacion: MetodoValidacion | None = None
    validado_por: PydanticObjectId | None = None
    fecha_checkin: datetime | None = None
    respuestas_formulario: list[RespuestaFormulario] = Field(default_factory=list)
    requiere_pago: bool = False
    pago_id: PydanticObjectId | None = None
    fecha_registro: datetime = Field(default_factory=utcnow)
    fecha_cancelacion: datetime | None = None
    # Derivado — ver docstring del módulo. Mantenido por registration_service,
    # solo existe para que el índice único parcial de abajo pueda expresarse
    # con una igualdad (lo único soportado por partialFilterExpression).
    activa: bool = True
    created_at: datetime = Field(default_factory=utcnow)
    updated_at: datetime = Field(default_factory=utcnow)

    class Settings:
        name = "registrations"
        indexes = [
            IndexModel(
                [("usuario_id", 1), ("evento_id", 1)],
                unique=True,
                partialFilterExpression={"activa": True},
            ),
            "evento_id",
            "usuario_id",
            "estado_asistencia",
        ]
