"""Lógica de negocio de autenticación — ver product.md secciones 4.1, 7 (regla #1) y 8.1.

Decisiones tomadas que no estaban 100% explícitas en las specs (revisar):
- `rol` por defecto para autoregistro (público o universitario) es `estudiante`:
  el enum de database.md no tiene un valor genérico "usuario"/"publico", y
  `docente` requeriría un selector que no está definido en el flujo de CU-01.
- OTP: 6 dígitos, expira a los 15 minutos (product.md solo dice "tiempo
  limitado", no da un número).
- Máximo 5 intentos por código (`intentos`) antes de invalidarlo y forzar
  `/auth/resend-otp` — no especificado en las specs, agregado como mitigación
  básica de fuerza bruta ya que api.md solo menciona rate limiting a nivel de
  red para `/auth/*`.
- `/auth/forgot-password` siempre responde el mismo mensaje genérico exista o
  no el correo, para no filtrar qué correos están registrados.
"""

import secrets
from datetime import UTC, datetime, timedelta

from jose import JWTError

from app.core.exceptions import ConflictError, NotFoundError, UnauthorizedError, ValidationAppError
from app.core.security import (
    create_access_token,
    create_refresh_token,
    decode_token,
    hash_password,
    verify_password,
)
from app.core.time import ensure_aware, utcnow
from app.models.enums import (
    DocumentoVerificado,
    EstadoAprobacion,
    EstadoCuenta,
    Rol,
    TipoUsuario,
    TipoVerificationCode,
)
from app.models.institution import Institution
from app.models.invalidated_token import InvalidatedToken
from app.models.user import User
from app.models.verification_code import VerificationCode
from app.schemas.auth import (
    AccessTokenResponse,
    ForgotPasswordRequest,
    LoginRequest,
    LogoutRequest,
    MessageResponse,
    RefreshRequest,
    RegisterRequest,
    RegisterResponse,
    ResendOtpRequest,
    ResetPasswordRequest,
    TokenResponse,
    VerifyEmailRequest,
)
from app.schemas.user import UserPublic
from app.services.email_service import get_email_service

OTP_EXPIRE_MINUTES = 15
MAX_OTP_ATTEMPTS = 5


def _generate_otp() -> str:
    return f"{secrets.randbelow(1_000_000):06d}"


async def _find_institution_by_domain(dominio: str) -> Institution | None:
    return await Institution.find_one(
        Institution.dominios_correo == dominio,
        Institution.estado_aprobacion == EstadoAprobacion.APROBADO,
    )


async def _issue_otp(correo: str, tipo: TipoVerificationCode, usuario_id=None) -> str:
    codigo = _generate_otp()
    await VerificationCode(
        usuario_id=usuario_id,
        correo=correo,
        codigo=codigo,
        tipo=tipo,
        expira_en=utcnow() + timedelta(minutes=OTP_EXPIRE_MINUTES),
    ).insert()
    await get_email_service().send_otp(correo, codigo)
    return codigo


async def _consume_otp(correo: str, tipo: TipoVerificationCode, codigo: str) -> None:
    """Valida un OTP y lo marca `usado`. Levanta `ValidationAppError` si no aplica."""
    code_doc = (
        await VerificationCode.find(
            VerificationCode.correo == correo,
            VerificationCode.tipo == tipo,
            VerificationCode.usado == False,  # noqa: E712
        )
        .sort(-VerificationCode.created_at)
        .first_or_none()
    )
    if code_doc is None or ensure_aware(code_doc.expira_en) < utcnow():
        raise ValidationAppError("Código no encontrado o expirado.", code="OTP_INVALID")

    if code_doc.codigo != codigo:
        code_doc.intentos += 1
        if code_doc.intentos >= MAX_OTP_ATTEMPTS:
            code_doc.usado = True
        await code_doc.save()
        raise ValidationAppError("Código incorrecto.", code="OTP_INVALID")

    code_doc.usado = True
    await code_doc.save()


async def register(data: RegisterRequest) -> RegisterResponse:
    correo = data.correo.lower()
    if await User.find_one(User.correo == correo):
        raise ConflictError("Ya existe una cuenta con este correo.", code="EMAIL_ALREADY_EXISTS")

    dominio = correo.split("@", 1)[1]
    institucion = await _find_institution_by_domain(dominio)

    if institucion is not None:
        user = User(
            nombres=data.nombres,
            apellidos=data.apellidos,
            correo=correo,
            password_hash=hash_password(data.password),
            tipo_usuario=TipoUsuario.UNIVERSITARIO,
            rol=Rol.ESTUDIANTE,
            institucion_id=institucion.id,
            correo_verificado=False,
            documento_verificado=DocumentoVerificado.PENDIENTE,
        )
        await user.insert()
        await _issue_otp(correo, TipoVerificationCode.VERIFICACION_CORREO, usuario_id=user.id)
        requiere_verificacion = True
    else:
        user = User(
            nombres=data.nombres,
            apellidos=data.apellidos,
            correo=correo,
            password_hash=hash_password(data.password),
            tipo_usuario=TipoUsuario.PUBLICO,
            rol=Rol.ESTUDIANTE,
            institucion_id=None,
            correo_verificado=True,
            documento_verificado=DocumentoVerificado.NO_APLICA,
        )
        await user.insert()
        requiere_verificacion = False

    return RegisterResponse(
        user=UserPublic.from_user(user), requiere_verificacion_correo=requiere_verificacion
    )


async def verify_email(data: VerifyEmailRequest) -> MessageResponse:
    correo = data.correo.lower()
    await _consume_otp(correo, TipoVerificationCode.VERIFICACION_CORREO, data.codigo)

    user = await User.find_one(User.correo == correo)
    if user is None:
        raise NotFoundError("Usuario no encontrado.")

    user.correo_verificado = True
    user.updated_at = utcnow()
    await user.save()
    return MessageResponse(detail="Correo verificado correctamente.")


async def resend_otp(data: ResendOtpRequest) -> MessageResponse:
    correo = data.correo.lower()
    user = await User.find_one(User.correo == correo)

    if data.tipo == TipoVerificationCode.VERIFICACION_CORREO:
        if user is None:
            raise NotFoundError("Usuario no encontrado.")
        if user.correo_verificado:
            raise ConflictError("El correo ya está verificado.", code="EMAIL_ALREADY_VERIFIED")
        await _issue_otp(correo, data.tipo, usuario_id=user.id)
    else:
        # recuperacion_password: no revelar si el correo existe o no.
        if user is not None:
            await _issue_otp(correo, data.tipo, usuario_id=user.id)

    return MessageResponse(detail="Código reenviado.")


async def login(data: LoginRequest) -> TokenResponse:
    correo = data.correo.lower()
    user = await User.find_one(User.correo == correo)
    if user is None or not verify_password(data.password, user.password_hash):
        raise UnauthorizedError("Correo o contraseña inválidos.", code="INVALID_CREDENTIALS")
    if user.estado_cuenta != EstadoCuenta.ACTIVO:
        raise UnauthorizedError("La cuenta no está activa.", code="ACCOUNT_NOT_ACTIVE")

    return TokenResponse(
        access_token=create_access_token(str(user.id)),
        refresh_token=create_refresh_token(str(user.id)),
    )


async def refresh(data: RefreshRequest) -> AccessTokenResponse:
    try:
        payload = decode_token(data.refresh_token, expected_type="refresh")
    except JWTError as exc:
        raise UnauthorizedError("Refresh token inválido o expirado.") from exc

    jti = payload.get("jti")
    if jti and await InvalidatedToken.find_one(InvalidatedToken.jti == jti):
        raise UnauthorizedError("Refresh token invalidado (se cerró sesión).")

    user = await User.get(payload["sub"])
    if user is None or user.estado_cuenta != EstadoCuenta.ACTIVO:
        raise UnauthorizedError("Usuario no encontrado o cuenta no activa.")

    return AccessTokenResponse(access_token=create_access_token(str(user.id)))


async def forgot_password(data: ForgotPasswordRequest) -> MessageResponse:
    correo = data.correo.lower()
    user = await User.find_one(User.correo == correo)
    if user is not None:
        await _issue_otp(correo, TipoVerificationCode.RECUPERACION_PASSWORD, usuario_id=user.id)
    return MessageResponse(detail="Si el correo existe, se envió un código de recuperación.")


async def reset_password(data: ResetPasswordRequest) -> MessageResponse:
    correo = data.correo.lower()
    user = await User.find_one(User.correo == correo)
    if user is None:
        # Mismo código de error que un OTP inválido: no revelar si el correo existe.
        raise ValidationAppError("Código no encontrado o expirado.", code="OTP_INVALID")

    await _consume_otp(correo, TipoVerificationCode.RECUPERACION_PASSWORD, data.codigo)

    user.password_hash = hash_password(data.nueva_password)
    user.updated_at = utcnow()
    await user.save()
    return MessageResponse(detail="Contraseña actualizada correctamente.")


async def logout(data: LogoutRequest, current_user: User) -> MessageResponse:
    try:
        payload = decode_token(data.refresh_token, expected_type="refresh")
    except JWTError as exc:
        raise UnauthorizedError("Refresh token inválido.") from exc

    if payload["sub"] != str(current_user.id):
        raise UnauthorizedError("El refresh token no pertenece al usuario autenticado.")

    expira_en = datetime.fromtimestamp(payload["exp"], tz=UTC)
    await InvalidatedToken(jti=payload["jti"], expira_en=expira_en).insert()
    return MessageResponse(detail="Sesión cerrada.")
