"""Pagos simulados — ver product.md sección 7 regla #9 y database.md sección
11 (`payments_simulated`).

# MOCK: no se integra ninguna pasarela de pago real (Stripe/Culqi/Niubiz).
# `simulate_payment` simplemente crea un registro `pagado_simulado` y
# resuelve la obligación de pago de la inscripción — no se cobra dinero real
# en ningún punto de este módulo.
"""

from app.core.exceptions import ConflictError, ForbiddenError, NotFoundError
from app.core.time import utcnow
from app.models.enums import EstadoPagoSimulado, MetodoSimulado
from app.models.event import Event
from app.models.payment_simulated import PaymentSimulated
from app.models.registration import Registration
from app.models.user import User
from app.schemas.registration import RegistrationPublic


async def simulate_payment(
    current_user: User,
    registration_id: str,
    metodo_simulado: MetodoSimulado = MetodoSimulado.TARJETA_SIMULADA,
) -> RegistrationPublic:
    registration = await Registration.get(registration_id)
    if registration is None:
        raise NotFoundError("Inscripción no encontrada.")
    if registration.usuario_id != current_user.id:
        raise ForbiddenError("No puedes pagar la inscripción de otro usuario.")
    # Ojo con el orden: una vez pagada, `requiere_pago` pasa a False (ver
    # abajo), así que hay que distinguir "ya pagada" de "nunca requirió pago"
    # ANTES de mirar `requiere_pago`, o un segundo intento de pago devolvería
    # el código equivocado (PAYMENT_NOT_REQUIRED en vez de ALREADY_PAID).
    if registration.pago_id is not None:
        raise ConflictError("Esta inscripción ya fue pagada.", code="ALREADY_PAID")
    if not registration.requiere_pago:
        raise ConflictError("Esta inscripción no requiere pago.", code="PAYMENT_NOT_REQUIRED")

    event = await Event.get(registration.evento_id)
    if event is None:
        raise NotFoundError("Evento no encontrado.")

    # MOCK: "cobra" un monto simulado sin tocar ninguna pasarela real.
    payment = await PaymentSimulated(
        registration_id=registration.id,
        usuario_id=current_user.id,
        evento_id=event.id,
        monto=event.precio_simulado or 0.0,
        moneda=event.moneda or "PEN",
        estado=EstadoPagoSimulado.PAGADO_SIMULADO,
        metodo_simulado=metodo_simulado,
    ).insert()

    registration.pago_id = payment.id
    registration.requiere_pago = False
    registration.updated_at = utcnow()
    await registration.save()

    return RegistrationPublic.from_registration(registration)
