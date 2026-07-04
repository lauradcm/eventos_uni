"""Endpoints `/registrations` — ver api.md sección 5.

`POST /registrations/{id}/simulate-payment` vive acá también (Parte C).
`POST /registrations/{id}/check-in-code` y `PATCH
/registrations/{id}/mark-attendance` de api.md sección 5 NO están
implementados: son de Fase 7 (asistencia), que no existe todavía.
"""

from fastapi import APIRouter, Depends

from app.dependencies.auth import get_current_user
from app.models.user import User
from app.schemas.payment import SimulatePaymentRequest
from app.schemas.registration import RegistrationPublic
from app.services import payment_simulated_service, registration_service

router = APIRouter(prefix="/registrations", tags=["registrations"])


@router.get("/me", response_model=list[RegistrationPublic])
async def list_my_registrations(
    current_user: User = Depends(get_current_user),
) -> list[RegistrationPublic]:
    return await registration_service.list_my_registrations(current_user)


@router.delete("/{registration_id}", response_model=RegistrationPublic)
async def cancel_registration(
    registration_id: str, current_user: User = Depends(get_current_user)
) -> RegistrationPublic:
    return await registration_service.cancel_registration(current_user, registration_id)


@router.post("/{registration_id}/simulate-payment", response_model=RegistrationPublic)
async def simulate_payment(
    registration_id: str,
    data: SimulatePaymentRequest = SimulatePaymentRequest(),
    current_user: User = Depends(get_current_user),
) -> RegistrationPublic:
    return await payment_simulated_service.simulate_payment(
        current_user, registration_id, data.metodo_simulado
    )
