"""DTOs para `payments_simulated` — ver database.md sección 11 y api.md
`/registrations/{id}/simulate-payment`.

MOCK: no hay pasarela de pago real, ver payment_simulated_service.py.
"""

from datetime import datetime

from pydantic import BaseModel

from app.models.enums import EstadoPagoSimulado, MetodoSimulado


class SimulatePaymentRequest(BaseModel):
    metodo_simulado: MetodoSimulado = MetodoSimulado.TARJETA_SIMULADA


class PaymentSimulatedPublic(BaseModel):
    id: str
    registration_id: str
    usuario_id: str
    evento_id: str
    monto: float
    moneda: str
    estado: EstadoPagoSimulado
    metodo_simulado: MetodoSimulado
    created_at: datetime

    @classmethod
    def from_payment(cls, payment) -> "PaymentSimulatedPublic":
        return cls(
            id=str(payment.id),
            registration_id=str(payment.registration_id),
            usuario_id=str(payment.usuario_id),
            evento_id=str(payment.evento_id),
            monto=payment.monto,
            moneda=payment.moneda,
            estado=payment.estado,
            metodo_simulado=payment.metodo_simulado,
            created_at=payment.created_at,
        )
