"""Seed de identidad (Parte A/B/C) — usuarios de prueba variados para poder
loguearse desde el frontend con cada combinación de rol/estado de
verificación, sobre la institución `test.edu.pe` ya sembrada en Fase 1/2.

Idempotente: cada usuario se busca por correo antes de insertar.

Uso (desde `backend/`, con el venv activo):
    .venv/bin/python scripts/seed_identity.py
"""

import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from beanie import init_beanie  # noqa: E402
from motor.motor_asyncio import AsyncIOMotorClient  # noqa: E402

from app.core.config import get_settings  # noqa: E402
from app.core.security import hash_password  # noqa: E402
from app.models.document_verification import DocumentVerification  # noqa: E402
from app.models.enums import (  # noqa: E402
    DocumentoVerificado,
    ResultadoVerificacion,
    Rol,
    TipoDocumento,
    TipoUsuario,
)
from app.models.institution import Institution  # noqa: E402
from app.models.invalidated_token import InvalidatedToken  # noqa: E402
from app.models.user import User  # noqa: E402
from app.models.verification_code import VerificationCode  # noqa: E402

SEED_DOMAIN = "test.edu.pe"
PASSWORD = "password123"


async def _ensure_user(**fields) -> tuple[User, bool]:
    existing = await User.find_one(User.correo == fields["correo"])
    if existing is not None:
        return existing, False
    user = await User(**fields).insert()
    return user, True


async def _ensure_document_verification(
    user: User, resultado: ResultadoVerificacion, texto: str, similitud: float
) -> None:
    existing = await DocumentVerification.find_one(DocumentVerification.usuario_id == user.id)
    if existing is not None:
        return
    await DocumentVerification(
        usuario_id=user.id,
        tipo_documento=TipoDocumento.CARNET_UNIVERSITARIO,
        imagen_url="/uploads/seed-placeholder.jpg",
        texto_extraido_ocr=texto,
        nombre_detectado=texto,
        porcentaje_similitud=similitud,
        resultado=resultado,
    ).insert()


async def main() -> None:
    settings = get_settings()
    if not settings.mongodb_uri:
        raise SystemExit(
            "MONGODB_URI no está configurada en backend/.env — no se puede correr el seed."
        )

    client = AsyncIOMotorClient(settings.mongodb_uri)
    await init_beanie(
        database=client[settings.mongodb_db_name],
        document_models=[
            User,
            VerificationCode,
            Institution,
            InvalidatedToken,
            DocumentVerification,
        ],
    )

    institucion = await Institution.find_one(Institution.dominios_correo == SEED_DOMAIN)
    if institucion is None:
        raise SystemExit(
            f"No existe una institución con dominio {SEED_DOMAIN!r}. Corre "
            "scripts/seed.py (Fase 1/2) primero."
        )

    # --- Confirma que lo sembrado en Fase 2 (admin/super_admin) sigue ahí ---
    admin = await User.find_one(User.correo == f"admin@{SEED_DOMAIN}")
    super_admin = await User.find_one(User.correo == "super-admin@unieventos.app")
    admin_status = "OK" if admin else "FALTA"
    super_admin_status = "OK" if super_admin else "FALTA"
    print(f"[check] admin_institucion Fase 2: {admin_status} (admin@{SEED_DOMAIN})")
    print(f"[check] super_admin Fase 2: {super_admin_status} (super-admin@unieventos.app)")

    # --- Staff de institución (no quedó ningún seed persistente de Fase 2) ---
    staff, created = await _ensure_user(
        nombres="Sofía",
        apellidos="Staff",
        correo=f"staff@{SEED_DOMAIN}",
        password_hash=hash_password(PASSWORD),
        tipo_usuario=TipoUsuario.UNIVERSITARIO,
        rol=Rol.STAFF_INSTITUCION,
        institucion_id=institucion.id,
        permisos=["gestionar_asistencia", "ver_reportes"],
        correo_verificado=True,
        documento_verificado=DocumentoVerificado.VERIFICADO,
    )
    print(f"[seed] staff_institucion {'creado' if created else 'ya existía'}: {staff.correo}")

    # --- 2 estudiantes verificados ---
    for nombres, apellidos, correo in [
        ("María", "López", f"maria.lopez@{SEED_DOMAIN}"),
        ("Jorge", "Ramírez", f"jorge.ramirez@{SEED_DOMAIN}"),
    ]:
        user, created = await _ensure_user(
            nombres=nombres,
            apellidos=apellidos,
            correo=correo,
            password_hash=hash_password(PASSWORD),
            tipo_usuario=TipoUsuario.UNIVERSITARIO,
            rol=Rol.ESTUDIANTE,
            institucion_id=institucion.id,
            correo_verificado=True,
            documento_verificado=DocumentoVerificado.VERIFICADO,
        )
        status = "creado" if created else "ya existía"
        print(f"[seed] estudiante verificado {status}: {user.correo}")
        await _ensure_document_verification(
            user,
            ResultadoVerificacion.APROBADO_AUTOMATICO,
            texto=f"{nombres} {apellidos}",
            similitud=100.0,
        )

    # --- 1 estudiante en pendiente_revision (para probar la cola de revisión) ---
    pendiente, created = await _ensure_user(
        nombres="Karla",
        apellidos="Mendoza",
        correo=f"karla.mendoza@{SEED_DOMAIN}",
        password_hash=hash_password(PASSWORD),
        tipo_usuario=TipoUsuario.UNIVERSITARIO,
        rol=Rol.ESTUDIANTE,
        institucion_id=institucion.id,
        correo_verificado=True,
        documento_verificado=DocumentoVerificado.PENDIENTE,
    )
    status = "creado" if created else "ya existía"
    print(f"[seed] estudiante pendiente_revision {status}: {pendiente.correo}")
    await _ensure_document_verification(
        pendiente,
        ResultadoVerificacion.PENDIENTE_REVISION,
        texto="texto ocr no concluyente",
        similitud=32.0,
    )

    # --- 1 usuario público (correo no institucional) ---
    publico, created = await _ensure_user(
        nombres="Diego",
        apellidos="Torres",
        correo="diego.torres.publico@gmail.com",
        password_hash=hash_password(PASSWORD),
        tipo_usuario=TipoUsuario.PUBLICO,
        rol=Rol.ESTUDIANTE,
        correo_verificado=True,
    )
    print(f"[seed] usuario público {'creado' if created else 'ya existía'}: {publico.correo}")


if __name__ == "__main__":
    asyncio.run(main())
