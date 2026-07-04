"""Endpoints `/registrations` — ver api.md sección 5.

`POST /registrations/{id}/simulate-payment` vive acá también (Parte C, Fase
6). `POST /registrations/{id}/check-in-code` y `PATCH
/registrations/{id}/mark-attendance` (Fase 7, asistencia) también viven acá.
"""

from fastapi import APIRouter, Depends

from app.dependencies.auth import get_current_user, require_institution_staff
from app.models.enums import PermisoStaff
from app.models.user import User
from app.schemas.attendance import MarkAttendanceRequest, RedeemAttendanceCodeRequest
from app.schemas.payment import SimulatePaymentRequest
from app.schemas.registration import RegistrationPublic
from app.services import attendance_service, payment_simulated_service, registration_service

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


@router.post("/{registration_id}/check-in-code", response_model=RegistrationPublic)
async def check_in_with_code(
    registration_id: str,
    data: RedeemAttendanceCodeRequest,
    current_user: User = Depends(get_current_user),
) -> RegistrationPublic:
    return await attendance_service.redeem_code(current_user, registration_id, data.codigo)


@router.patch("/{registration_id}/mark-attendance", response_model=RegistrationPublic)
async def mark_attendance(
    registration_id: str,
    data: MarkAttendanceRequest,
    current_user: User = Depends(require_institution_staff(PermisoStaff.GESTIONAR_ASISTENCIA)),
) -> RegistrationPublic:
    return await attendance_service.mark_attendance_manual(
        current_user, registration_id, data.asistio
    )
