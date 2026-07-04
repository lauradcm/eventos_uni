"""Lógica de negocio de instituciones — ver product.md secciones 4.2 (CU-20 a
CU-23, CU-33) y 4.3 (CU-40, CU-41).

Decisiones tomadas que no estaban explícitas en las specs (revisar):
- `POST /institutions` crea la institución (en `pendiente`) Y su primer
  `admin_institucion` en el mismo request: api.md no dice cómo se crea esa
  cuenta, y sin ella `admin_contacto_id` (requerido por database.md) no se
  puede completar. El admin queda `correo_verificado=True` de una — no pasa
  por el flujo de OTP de Fase 1, porque de todos modos no puede hacer nada
  útil (crear eventos, etc.) hasta que el Super Admin apruebe la institución.
- Alta de staff (`POST /institutions/me/staff`) pide la contraseña inicial
  directamente en el body en vez de un flujo de invitación por correo — no
  hay ningún mecanismo de invite-link en las specs de esta fase.
- "Dar de baja" staff (`PATCH .../staff/{id}` con `activo=false`) marca
  `estado_cuenta=suspendido`, no `eliminado` — es reversible, coherente con
  el soft-delete de database.md.
- `reject`/`suspend` solo se pueden aplicar desde el estado que tiene sentido
  (`reject` solo si está `pendiente`, `suspend` solo si está `aprobado`) —
  para no dejar transiciones de estado ambiguas.
- Dos instituciones no pueden compartir un dominio de correo (no está escrito
  en las reglas de negocio, pero si se permitiera, `auth_service` no podría
  decidir a cuál institución clasificar a un usuario que se registra con ese
  dominio).
"""

from app.core.exceptions import ConflictError, NotFoundError
from app.core.security import hash_password
from app.core.time import utcnow
from app.models.enums import EstadoAprobacion, EstadoCuenta, Rol, TipoUsuario
from app.models.institution import Institution
from app.models.user import User
from app.schemas.institution import (
    CreateStaffRequest,
    InstitutionMe,
    InstitutionPublic,
    RegisterInstitutionRequest,
    RegisterInstitutionResponse,
    RejectInstitutionRequest,
    UpdateInstitutionRequest,
    UpdateStaffRequest,
)
from app.schemas.user import UserPublic


def _to_institution_me(institution: Institution) -> InstitutionMe:
    return InstitutionMe(
        id=str(institution.id),
        nombre=institution.nombre,
        tipo_institucion=institution.tipo_institucion,
        identificador_legal=institution.identificador_legal,
        ciudad=institution.ciudad,
        pais=institution.pais,
        descripcion=institution.descripcion,
        logo_url=institution.logo_url,
        dominios_correo=institution.dominios_correo,
        admin_contacto_id=str(institution.admin_contacto_id),
        estado_aprobacion=institution.estado_aprobacion,
        motivo_rechazo=institution.motivo_rechazo,
        aprobado_por=str(institution.aprobado_por) if institution.aprobado_por else None,
        fecha_aprobacion=institution.fecha_aprobacion,
        estado=institution.estado,
        created_at=institution.created_at,
    )


async def _ensure_domains_available(dominios: list[str], exclude_institution_id=None) -> None:
    for dominio in dominios:
        existing = await Institution.find_one(Institution.dominios_correo == dominio)
        if existing is not None and existing.id != exclude_institution_id:
            raise ConflictError(
                f"El dominio {dominio!r} ya está en uso por otra institución.",
                code="DOMAIN_ALREADY_IN_USE",
            )


async def _get_institution_or_404(institution_id: str) -> Institution:
    institution = await Institution.get(institution_id)
    if institution is None:
        raise NotFoundError("Institución no encontrada.")
    return institution


async def _get_own_institution(current_user: User) -> Institution:
    if current_user.institucion_id is None:
        raise NotFoundError("Este usuario no tiene institución asociada.")
    return await _get_institution_or_404(str(current_user.institucion_id))


async def register(data: RegisterInstitutionRequest) -> RegisterInstitutionResponse:
    correo = data.admin_correo.lower()
    if await User.find_one(User.correo == correo):
        raise ConflictError("Ya existe una cuenta con este correo.", code="EMAIL_ALREADY_EXISTS")

    await _ensure_domains_available(data.dominios_correo)

    admin = await User(
        nombres=data.admin_nombres,
        apellidos=data.admin_apellidos,
        correo=correo,
        password_hash=hash_password(data.admin_password),
        tipo_usuario=TipoUsuario.UNIVERSITARIO,
        rol=Rol.ADMIN_INSTITUCION,
        correo_verificado=True,
    ).insert()

    institution = await Institution(
        nombre=data.nombre,
        tipo_institucion=data.tipo_institucion,
        identificador_legal=data.identificador_legal,
        ciudad=data.ciudad,
        pais=data.pais,
        descripcion=data.descripcion,
        dominios_correo=data.dominios_correo,
        admin_contacto_id=admin.id,
        estado_aprobacion=EstadoAprobacion.PENDIENTE,
    ).insert()

    admin.institucion_id = institution.id
    await admin.save()

    return RegisterInstitutionResponse(
        institution=_to_institution_me(institution), admin=UserPublic.from_user(admin)
    )


async def get_public(institution_id: str) -> InstitutionPublic:
    institution = await _get_institution_or_404(institution_id)
    return InstitutionPublic(
        id=str(institution.id),
        nombre=institution.nombre,
        logo_url=institution.logo_url,
        descripcion=institution.descripcion,
    )


async def get_mine(current_user: User) -> InstitutionMe:
    institution = await _get_own_institution(current_user)
    return _to_institution_me(institution)


async def update_mine(current_user: User, data: UpdateInstitutionRequest) -> InstitutionMe:
    institution = await _get_own_institution(current_user)

    if data.dominios_correo is not None:
        await _ensure_domains_available(data.dominios_correo, exclude_institution_id=institution.id)
        institution.dominios_correo = data.dominios_correo
    if data.logo_url is not None:
        institution.logo_url = data.logo_url
    if data.descripcion is not None:
        institution.descripcion = data.descripcion

    institution.updated_at = utcnow()
    await institution.save()
    return _to_institution_me(institution)


async def list_staff(current_user: User) -> list[UserPublic]:
    staff = await User.find(
        User.institucion_id == current_user.institucion_id,
        User.rol == Rol.STAFF_INSTITUCION,
    ).to_list()
    return [UserPublic.from_user(user) for user in staff]


async def create_staff(current_user: User, data: CreateStaffRequest) -> UserPublic:
    correo = data.correo.lower()
    if await User.find_one(User.correo == correo):
        raise ConflictError("Ya existe una cuenta con este correo.", code="EMAIL_ALREADY_EXISTS")

    staff = await User(
        nombres=data.nombres,
        apellidos=data.apellidos,
        correo=correo,
        password_hash=hash_password(data.password),
        tipo_usuario=TipoUsuario.UNIVERSITARIO,
        rol=Rol.STAFF_INSTITUCION,
        institucion_id=current_user.institucion_id,
        permisos=[p.value for p in data.permisos],
        correo_verificado=True,
        creado_por=current_user.id,
    ).insert()

    return UserPublic.from_user(staff)


async def update_staff(current_user: User, user_id: str, data: UpdateStaffRequest) -> UserPublic:
    staff = await User.get(user_id)
    if (
        staff is None
        or staff.rol != Rol.STAFF_INSTITUCION
        or staff.institucion_id != current_user.institucion_id
    ):
        raise NotFoundError("Staff no encontrado en esta institución.")

    if data.permisos is not None:
        staff.permisos = [p.value for p in data.permisos]
    if data.activo is not None:
        staff.estado_cuenta = EstadoCuenta.ACTIVO if data.activo else EstadoCuenta.SUSPENDIDO

    staff.updated_at = utcnow()
    await staff.save()
    return UserPublic.from_user(staff)


async def list_pending() -> list[InstitutionMe]:
    pending = await Institution.find(
        Institution.estado_aprobacion == EstadoAprobacion.PENDIENTE
    ).to_list()
    return [_to_institution_me(i) for i in pending]


async def approve(current_user: User, institution_id: str) -> InstitutionMe:
    institution = await _get_institution_or_404(institution_id)
    if institution.estado_aprobacion != EstadoAprobacion.PENDIENTE:
        raise ConflictError("Solo se puede aprobar una institución en estado 'pendiente'.")

    institution.estado_aprobacion = EstadoAprobacion.APROBADO
    institution.aprobado_por = current_user.id
    institution.fecha_aprobacion = utcnow()
    institution.updated_at = utcnow()
    await institution.save()
    return _to_institution_me(institution)


async def reject(
    current_user: User, institution_id: str, data: RejectInstitutionRequest
) -> InstitutionMe:
    institution = await _get_institution_or_404(institution_id)
    if institution.estado_aprobacion != EstadoAprobacion.PENDIENTE:
        raise ConflictError("Solo se puede rechazar una institución en estado 'pendiente'.")

    institution.estado_aprobacion = EstadoAprobacion.RECHAZADO
    institution.motivo_rechazo = data.motivo
    institution.updated_at = utcnow()
    await institution.save()
    return _to_institution_me(institution)


async def suspend(current_user: User, institution_id: str) -> InstitutionMe:
    institution = await _get_institution_or_404(institution_id)
    if institution.estado_aprobacion != EstadoAprobacion.APROBADO:
        raise ConflictError("Solo se puede suspender una institución en estado 'aprobado'.")

    institution.estado_aprobacion = EstadoAprobacion.SUSPENDIDO
    institution.updated_at = utcnow()
    await institution.save()
    return _to_institution_me(institution)
