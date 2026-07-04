"""Seed de Fase 1 (institución de prueba) + migración/seed de Fase 2.

Fase 1 sembró una institución placeholder (`test.edu.pe`, solo con `nombre`,
`dominios_correo`, `estado_aprobacion`) para probar la clasificación por
dominio. Fase 2 reemplaza el modelo `Institution` por el completo de
database.md sección 3, que exige campos nuevos (`tipo_institucion`,
`identificador_legal`, `ciudad`, `pais`, `admin_contacto_id`, etc.) que ese
documento viejo no tiene. `_migrate_legacy_institution` lo actualiza en el
lugar (vía la colección Motor directa, sin pasar por Beanie, porque el modelo
nuevo fallaría al parsear el documento viejo) antes de que el resto del script
(o la app) intenten leerlo con el modelo completo.

También siembra:
- un usuario `super_admin` (necesario para poder aprobar/rechazar instituciones).
- el usuario `admin_institucion` dueño de la institución de prueba, si no existe.

Todo idempotente: seguro correrlo varias veces.

Uso (desde `backend/`, con el venv activo):
    .venv/bin/python scripts/seed.py
"""

import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from beanie import init_beanie  # noqa: E402
from motor.motor_asyncio import AsyncIOMotorClient  # noqa: E402

from app.core.config import get_settings  # noqa: E402
from app.core.security import hash_password  # noqa: E402
from app.core.time import utcnow  # noqa: E402
from app.models.enums import (  # noqa: E402
    EstadoActivo,
    EstadoAprobacion,
    Rol,
    TipoInstitucion,
    TipoUsuario,
)
from app.models.institution import Institution  # noqa: E402
from app.models.invalidated_token import InvalidatedToken  # noqa: E402
from app.models.user import User  # noqa: E402
from app.models.verification_code import VerificationCode  # noqa: E402

SEED_DOMAIN = "test.edu.pe"
SEED_INSTITUTION_NAME = "Universidad de Prueba (seed Fase 1)"

SUPER_ADMIN_CORREO = "super-admin@unieventos.app"
SUPER_ADMIN_PASSWORD = "SuperAdmin123!"  # solo desarrollo — ver resumen del chat, no en prod.

INSTITUTION_ADMIN_CORREO = f"admin@{SEED_DOMAIN}"
INSTITUTION_ADMIN_PASSWORD = "AdminInstitucion123!"


async def _migrate_legacy_institution(client: AsyncIOMotorClient, db_name: str) -> None:
    institutions = client[db_name]["institutions"]
    legacy_doc = await institutions.find_one(
        {"dominios_correo": SEED_DOMAIN, "tipo_institucion": {"$exists": False}}
    )
    if legacy_doc is None:
        return  # ya migrada, o no existe todavía (la crea _seed_institution) asdsad.

    users = client[db_name]["users"]
    admin_doc = await users.find_one({"correo": INSTITUTION_ADMIN_CORREO})
    if admin_doc is None:
        now = utcnow()
        result = await users.insert_one(
            {
                "nombres": "Admin",
                "apellidos": "Institución de Prueba",
                "correo": INSTITUTION_ADMIN_CORREO,
                "password_hash": hash_password(INSTITUTION_ADMIN_PASSWORD),
                "tipo_usuario": TipoUsuario.UNIVERSITARIO.value,
                "rol": Rol.ADMIN_INSTITUCION.value,
                "institucion_id": legacy_doc["_id"],
                "permisos": [],
                "correo_verificado": True,
                "documento_verificado": "no_aplica",
                "carrera": None,
                "ciclo_o_semestre": None,
                "foto_perfil_url": None,
                "expo_push_token": None,
                "estado_cuenta": "activo",
                "creado_por": None,
                "created_at": now,
                "updated_at": now,
            }
        )
        admin_id = result.inserted_id
        print(
            f"[migrate] Admin de institución creado: id={admin_id}, "
            f"correo={INSTITUTION_ADMIN_CORREO!r}"
        )
    else:
        admin_id = admin_doc["_id"]

    await institutions.update_one(
        {"_id": legacy_doc["_id"]},
        {
            "$set": {
                "tipo_institucion": TipoInstitucion.UNIVERSIDAD.value,
                "identificador_legal": "SEED-00000000",
                "ciudad": "Lima",
                "pais": "Perú",
                "descripcion": "Institución de prueba creada por scripts/seed.py (Fase 1).",
                "logo_url": None,
                "admin_contacto_id": admin_id,
                "motivo_rechazo": None,
                "aprobado_por": None,
                "fecha_aprobacion": legacy_doc.get("created_at", utcnow()),
                "estado": EstadoActivo.ACTIVO.value,
            }
        },
    )
    print(f"[migrate] Institución {legacy_doc['_id']} migrada al esquema completo de Fase 2.")


async def _seed_super_admin() -> None:
    existing = await User.find_one(User.correo == SUPER_ADMIN_CORREO)
    if existing is not None:
        print(f"[seed] super_admin ya existe: id={existing.id}, correo={SUPER_ADMIN_CORREO!r}")
        return

    user = await User(
        nombres="Super",
        apellidos="Admin",
        correo=SUPER_ADMIN_CORREO,
        password_hash=hash_password(SUPER_ADMIN_PASSWORD),
        tipo_usuario=TipoUsuario.PUBLICO,
        rol=Rol.SUPER_ADMIN,
        correo_verificado=True,
    ).insert()
    print(f"[seed] super_admin creado: id={user.id}, correo={SUPER_ADMIN_CORREO!r}")


async def _seed_institution() -> None:
    existing = await Institution.find_one(Institution.dominios_correo == SEED_DOMAIN)
    if existing is not None:
        print(f"[seed] Ya existe una institución con dominio {SEED_DOMAIN!r}: id={existing.id}")
        return

    admin = await User.find_one(User.correo == INSTITUTION_ADMIN_CORREO)
    if admin is None:
        admin = await User(
            nombres="Admin",
            apellidos="Institución de Prueba",
            correo=INSTITUTION_ADMIN_CORREO,
            password_hash=hash_password(INSTITUTION_ADMIN_PASSWORD),
            tipo_usuario=TipoUsuario.UNIVERSITARIO,
            rol=Rol.ADMIN_INSTITUCION,
            correo_verificado=True,
        ).insert()
        print(
            f"[seed] Admin de institución creado: id={admin.id}, "
            f"correo={INSTITUTION_ADMIN_CORREO!r}"
        )

    institucion = await Institution(
        nombre=SEED_INSTITUTION_NAME,
        tipo_institucion=TipoInstitucion.UNIVERSIDAD,
        identificador_legal="SEED-00000000",
        ciudad="Lima",
        pais="Perú",
        dominios_correo=[SEED_DOMAIN],
        admin_contacto_id=admin.id,
        estado_aprobacion=EstadoAprobacion.APROBADO,
        fecha_aprobacion=utcnow(),
    ).insert()

    admin.institucion_id = institucion.id
    await admin.save()

    print(f"[seed] Institución creada: id={institucion.id}, dominio={SEED_DOMAIN!r}")


async def main() -> None:
    settings = get_settings()
    if not settings.mongodb_uri:
        raise SystemExit(
            "MONGODB_URI no está configurada en backend/.env — no se puede correr el seed."
        )

    client = AsyncIOMotorClient(settings.mongodb_uri)

    # Paso 1 (raw, sin Beanie): migra el documento placeholder de Fase 1 si existe.
    await _migrate_legacy_institution(client, settings.mongodb_db_name)

    # Paso 2: ya son compatibles con el modelo completo, se puede usar Beanie.
    await init_beanie(
        database=client[settings.mongodb_db_name],
        document_models=[User, VerificationCode, Institution, InvalidatedToken],
    )

    await _seed_super_admin()
    await _seed_institution()


if __name__ == "__main__":
    asyncio.run(main())
