"""Lógica de negocio de asistencia — ver product.md CU-10, CU-29, CU-30,
sección 7 regla #6, sección 8.3.

Decisiones no explícitas en las specs:
- Ventana de validez: `ActivateAttendanceCodeRequest.duracion_minutos` (default
  15) desde el momento de activación — CU-29 permite "hora inicio/fin O
  duración en minutos", se eligió duración por ser más simple de operar desde
  un panel que se proyecta en vivo.
- "Al finalizar la ventana, el código se desactiva automáticamente" (8.3 paso
  4) se implementa de forma perezosa: no hay un cron/job de fondo, así que
  `get_current_code`/`redeem_code` desactivan el código vencido la primera vez
  que alguien lo consulta después de que pasó `fecha_hora_fin_validez`.
- Alfabeto del código excluye caracteres visualmente ambiguos (`0/O`, `1/I/L`)
  porque CU-29 dice que se proyecta/dice en voz alta durante el evento.
- Rate limiting del canje: máximo `MAX_INTENTOS_FALLIDOS` intentos
  FALLIDOS por (usuario, evento) en una ventana de `VENTANA_RATE_LIMIT_SEGUNDOS`
  segundos (colección `AttendanceRedeemAttempt` con TTL) — no especificado en
  las specs, mitigación básica de fuerza bruta pedida explícitamente por el
  usuario. Los intentos correctos no cuentan (no penaliza el uso normal).
- `mark_attendance_manual` también setea `fecha_checkin` (no solo
  `metodo_validacion`/`validado_por`) para que la auditoría de "cuándo" quede
  completa igual que con el canje por código.
"""

import secrets
import string
from datetime import timedelta

from app.core.exceptions import ConflictError, ForbiddenError, NotFoundError
from app.core.time import ensure_aware, utcnow
from app.models.attendance_code import AttendanceCode, AttendanceRedeemAttempt
from app.models.enums import (
    EstadoAsistencia,
    EstadoInscripcion,
    MetodoValidacion,
    ReferenciaTipo,
    TipoNotificacion,
)
from app.models.event import Event
from app.models.registration import Registration
from app.models.user import User
from app.schemas.attendance import (
    ActivateAttendanceCodeRequest,
    AttendanceCodePublic,
    AttendeePublic,
)
from app.schemas.registration import RegistrationPublic
from app.services import notification_service

_ALPHABET = "".join(c for c in string.ascii_uppercase + string.digits if c not in "01OIL")
_CODE_LENGTH = 6

MAX_INTENTOS_FALLIDOS = 5
VENTANA_RATE_LIMIT_SEGUNDOS = 60


async def _get_event_or_404(event_id: str) -> Event:
    event = await Event.get(event_id)
    if event is None:
        raise NotFoundError("Evento no encontrado.")
    return event


def _ensure_owns_event(current_user: User, event: Event) -> None:
    if event.institucion_id != current_user.institucion_id:
        raise ForbiddenError("No puedes gestionar la asistencia de otra institución.")


def _generate_code() -> str:
    return "".join(secrets.choice(_ALPHABET) for _ in range(_CODE_LENGTH))


async def _get_active_code(event_id) -> AttendanceCode | None:
    code = await AttendanceCode.find_one(
        AttendanceCode.evento_id == event_id,
        AttendanceCode.activo == True,  # noqa: E712
    )
    if code is None:
        return None
    if ensure_aware(code.fecha_hora_fin_validez) < utcnow():
        code.activo = False
        code.updated_at = utcnow()
        await code.save()
        return None
    return code


async def activate_code(
    current_user: User, event_id: str, data: ActivateAttendanceCodeRequest
) -> AttendanceCodePublic:
    event = await _get_event_or_404(event_id)
    _ensure_owns_event(current_user, event)

    await AttendanceCode.find(
        AttendanceCode.evento_id == event.id,
        AttendanceCode.activo == True,  # noqa: E712
    ).update({"$set": {"activo": False, "updated_at": utcnow()}})

    now = utcnow()
    code = await AttendanceCode(
        evento_id=event.id,
        codigo=_generate_code(),
        activado_por=current_user.id,
        fecha_hora_inicio_validez=now,
        fecha_hora_fin_validez=now + timedelta(minutes=data.duracion_minutos),
        activo=True,
    ).insert()

    # Regla #11 (product.md): notifica a los inscritos activos del evento
    # que el código de asistencia ya está habilitado.
    registrations = await Registration.find(
        Registration.evento_id == event.id,
        Registration.activa == True,  # noqa: E712
    ).to_list()
    for registration in registrations:
        await notification_service.create_and_send(
            registration.usuario_id,
            TipoNotificacion.CODIGO_HABILITADO,
            "Código de asistencia habilitado",
            f"Ya puedes registrar tu asistencia a '{event.titulo}' con el código proyectado.",
            referencia_tipo=ReferenciaTipo.EVENTO,
            referencia_id=event.id,
        )

    return AttendanceCodePublic.from_code(code)


async def deactivate_code(current_user: User, event_id: str) -> AttendanceCodePublic:
    event = await _get_event_or_404(event_id)
    _ensure_owns_event(current_user, event)

    code = await _get_active_code(event.id)
    if code is None:
        raise NotFoundError("No hay un código de asistencia activo para este evento.")

    code.activo = False
    code.updated_at = utcnow()
    await code.save()
    return AttendanceCodePublic.from_code(code)


async def get_current_code(current_user: User, event_id: str) -> AttendanceCodePublic:
    event = await _get_event_or_404(event_id)
    _ensure_owns_event(current_user, event)

    code = await _get_active_code(event.id)
    if code is None:
        raise NotFoundError("No hay un código de asistencia activo para este evento.")
    return AttendanceCodePublic.from_code(code)


async def _record_failed_attempt(usuario_id, evento_id) -> None:
    await AttendanceRedeemAttempt(
        usuario_id=usuario_id,
        evento_id=evento_id,
        expira_en=utcnow() + timedelta(seconds=VENTANA_RATE_LIMIT_SEGUNDOS),
    ).insert()


async def _ensure_not_rate_limited(usuario_id, evento_id) -> None:
    count = await AttendanceRedeemAttempt.find(
        AttendanceRedeemAttempt.usuario_id == usuario_id,
        AttendanceRedeemAttempt.evento_id == evento_id,
    ).count()
    if count >= MAX_INTENTOS_FALLIDOS:
        raise ConflictError(
            "Demasiados intentos incorrectos. Espera un momento antes de volver a intentar.",
            code="RATE_LIMITED",
        )


async def redeem_code(current_user: User, registration_id: str, codigo: str) -> RegistrationPublic:
    # La ruta es `/registrations/{id}/check-in-code` (api.md sección 5): el
    # `{id}` es la inscripción, no el evento — regla #6 exige justamente que
    # ya exista esa inscripción previa, así que se busca por su propio id en
    # vez de por (usuario_id, evento_id).
    registration = await Registration.get(registration_id)
    if registration is None:
        raise NotFoundError("Inscripción no encontrada.")
    if registration.usuario_id != current_user.id:
        raise ForbiddenError("No puedes canjear el código de la inscripción de otro usuario.")
    if not registration.activa:
        raise ConflictError(
            "No tienes una inscripción activa para este evento.", code="NO_REGISTRATION"
        )
    if registration.estado_asistencia == EstadoAsistencia.ASISTIO:
        raise ConflictError(
            "Ya registraste tu asistencia a este evento.", code="ALREADY_CHECKED_IN"
        )

    await _ensure_not_rate_limited(current_user.id, registration.evento_id)

    active_code = await _get_active_code(registration.evento_id)
    if active_code is None:
        raise ConflictError(
            "No hay un código de asistencia activo para este evento.", code="NO_ACTIVE_CODE"
        )

    if active_code.codigo.upper() != codigo.strip().upper():
        await _record_failed_attempt(current_user.id, registration.evento_id)
        raise ConflictError("Código incorrecto.", code="INVALID_CODE")

    registration.estado_asistencia = EstadoAsistencia.ASISTIO
    registration.metodo_validacion = MetodoValidacion.CODIGO
    registration.fecha_checkin = utcnow()
    registration.updated_at = utcnow()
    await registration.save()
    return RegistrationPublic.from_registration(registration)


async def mark_attendance_manual(
    current_user: User, registration_id: str, asistio: bool
) -> RegistrationPublic:
    registration = await Registration.get(registration_id)
    if registration is None:
        raise NotFoundError("Inscripción no encontrada.")

    event = await _get_event_or_404(str(registration.evento_id))
    _ensure_owns_event(current_user, event)

    registration.estado_asistencia = (
        EstadoAsistencia.ASISTIO if asistio else EstadoAsistencia.NO_ASISTIO
    )
    registration.metodo_validacion = MetodoValidacion.MANUAL
    registration.validado_por = current_user.id
    registration.fecha_checkin = utcnow() if asistio else None
    registration.updated_at = utcnow()
    await registration.save()
    return RegistrationPublic.from_registration(registration)


async def list_attendees(
    current_user: User, event_id: str, tab: str | None = None
) -> list[AttendeePublic]:
    event = await _get_event_or_404(event_id)
    _ensure_owns_event(current_user, event)

    conditions = [Registration.evento_id == event.id]
    if tab == "asistio":
        conditions.append(Registration.estado_asistencia == EstadoAsistencia.ASISTIO)
    elif tab == "no_asistio":
        conditions.append(Registration.estado_asistencia == EstadoAsistencia.NO_ASISTIO)
    elif tab == "en_espera":
        conditions.append(Registration.estado_inscripcion == EstadoInscripcion.EN_ESPERA)

    registrations = await Registration.find(*conditions).to_list()

    items = []
    for reg in registrations:
        user = await User.get(reg.usuario_id)
        if user is None:
            continue
        items.append(
            AttendeePublic(
                registration_id=str(reg.id),
                usuario_id=str(user.id),
                nombres=user.nombres,
                apellidos=user.apellidos,
                correo=user.correo,
                estado_inscripcion=reg.estado_inscripcion.value,
                estado_asistencia=reg.estado_asistencia,
                metodo_validacion=reg.metodo_validacion,
                fecha_checkin=reg.fecha_checkin,
            )
        )
    return items
