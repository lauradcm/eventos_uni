"""Documento Beanie `payments_simulated` — ver DATABASE.md sección 11.

MOCK: no hay pasarela real. `payment_simulated_service` solo crea este
registro con estado `pagado_simulado` — nunca se conecta a Stripe/Culqi/etc.
"""

from datetime import datetime

from beanie import Document, PydanticObjectId
from pydantic import Field

from app.core.time import utcnow
from app.models.enums import EstadoPagoSimulado, MetodoSimulado


class PaymentSimulated(Document):
    registration_id: PydanticObjectId
    usuario_id: PydanticObjectId
    evento_id: PydanticObjectId
    monto: float
    moneda: str
    estado: EstadoPagoSimulado = EstadoPagoSimulado.PAGADO_SIMULADO
    metodo_simulado: MetodoSimulado = MetodoSimulado.TARJETA_SIMULADA
    created_at: datetime = Field(default_factory=utcnow)

    class Settings:
        name = "payments_simulated"
