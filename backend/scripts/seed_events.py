"""Seed de eventos/inscripciones (Fases 4-6) — usa la institución `test.edu.pe`
y los usuarios ya sembrados por `seed.py`/`seed_identity.py`.

Idempotente: cada evento se busca por `titulo` + `institucion_id` antes de
insertar.

Uso (desde `backend/`, con el venv activo):
    .venv/bin/python scripts/seed_events.py
"""

import asyncio
import sys
from datetime import timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from beanie import init_beanie  # noqa: E402
from motor.motor_asyncio import AsyncIOMotorClient  # noqa: E402

from app.core.config import get_settings  # noqa: E402
from app.core.time import utcnow  # noqa: E402
from app.models.document_verification import DocumentVerification  # noqa: E402
from app.models.enums import (  # noqa: E402
    CategoriaEvento,
    EstadoEvento,
    EstadoInscripcion,
    Modalidad,
    Visibilidad,
)
from app.models.event import Event  # noqa: E402
from app.models.institution import Institution  # noqa: E402
from app.models.invalidated_token import InvalidatedToken  # noqa: E402
from app.models.payment_simulated import PaymentSimulated  # noqa: E402
from app.models.registration import Registration  # noqa: E402
from app.models.user import User  # noqa: E402
from app.models.verification_code import VerificationCode  # noqa: E402

SEED_DOMAIN = "test.edu.pe"


async def _ensure_event(institucion_id, creado_por_id, **fields) -> tuple[Event, bool]:
    existing = await Event.find_one(
        Event.institucion_id == institucion_id, Event.titulo == fields["titulo"]
    )
    if existing is not None:
        return existing, False
    event = await Event(institucion_id=institucion_id, creado_por=creado_por_id, **fields).insert()
    return event, True


async def _ensure_registration(usuario_id, evento_id, estado: EstadoInscripcion) -> tuple:
    existing = await Registration.find_one(
        Registration.usuario_id == usuario_id,
        Registration.evento_id == evento_id,
        Registration.activa == True,  # noqa: E712
    )
    if existing is not None:
        return existing, False
    registration = await Registration(
        usuario_id=usuario_id,
        evento_id=evento_id,
        estado_inscripcion=estado,
        activa=True,
    ).insert()
    return registration, True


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
            Event,
            Registration,
            PaymentSimulated,
        ],
    )

    institucion = await Institution.find_one(Institution.dominios_correo == SEED_DOMAIN)
    if institucion is None:
        raise SystemExit(
            f"No existe institución con dominio {SEED_DOMAIN!r}. Corre seed.py primero."
        )

    admin = await User.find_one(User.correo == f"admin@{SEED_DOMAIN}")
    if admin is None:
        raise SystemExit("No existe admin@test.edu.pe. Corre seed.py primero.")

    maria = await User.find_one(User.correo == f"maria.lopez@{SEED_DOMAIN}")
    jorge = await User.find_one(User.correo == f"jorge.ramirez@{SEED_DOMAIN}")
    if maria is None or jorge is None:
        raise SystemExit(
            "Faltan maria.lopez/jorge.ramirez @test.edu.pe. Corre seed_identity.py primero."
        )

    ahora = utcnow()
    created_events = []

    conferencia, created = await _ensure_event(
        institucion.id,
        admin.id,
        titulo="Conferencia de IA en la Nube",
        descripcion="Charlas sobre IA generativa y cómputo en la nube.",
        categoria=CategoriaEvento.CONFERENCIA,
        modalidad=Modalidad.HIBRIDO,
        ubicacion={"ciudad": "Lima", "coordenadas": {"lat": -12.046, "lng": -77.043}},
        fecha_hora_inicio=ahora + timedelta(days=7),
        fecha_hora_fin=ahora + timedelta(days=7, hours=3),
        cupo_maximo=50,
        visibilidad=Visibilidad.PUBLICO,
        estado=EstadoEvento.PUBLICADO,
    )
    created_events.append((conferencia, created))

    hackathon, created = await _ensure_event(
        institucion.id,
        admin.id,
        titulo="Hackathon UniEventos 2026",
        descripcion="48 horas construyendo proyectos en equipo. Incluye certificado.",
        categoria=CategoriaEvento.HACKATHON,
        modalidad=Modalidad.PRESENCIAL,
        ubicacion={"ciudad": "Lima", "coordenadas": {"lat": -12.055, "lng": -77.033}},
        fecha_hora_inicio=ahora + timedelta(days=14),
        fecha_hora_fin=ahora + timedelta(days=16),
        cupo_maximo=30,
        visibilidad=Visibilidad.PRIVADO,
        estado=EstadoEvento.PUBLICADO,
        es_pagado=True,
        precio_simulado=25.0,
        moneda="PEN",
        requiere_verificacion_documento=True,
    )
    created_events.append((hackathon, created))

    taller, created = await _ensure_event(
        institucion.id,
        admin.id,
        titulo="Taller de React Native",
        descripcion="Introducción práctica a React Native con Expo.",
        categoria=CategoriaEvento.TALLER,
        modalidad=Modalidad.VIRTUAL,
        link_virtual="https://meet.example.com/react-native-taller",
        fecha_hora_inicio=ahora + timedelta(days=3),
        fecha_hora_fin=ahora + timedelta(days=3, hours=2),
        cupo_maximo=None,
        visibilidad=Visibilidad.PUBLICO,
        estado=EstadoEvento.PUBLICADO,
    )
    created_events.append((taller, created))

    seminario, created = await _ensure_event(
        institucion.id,
        admin.id,
        titulo="Seminario de Ciberseguridad",
        descripcion="Buenas prácticas de seguridad para desarrolladores.",
        categoria=CategoriaEvento.SEMINARIO,
        modalidad=Modalidad.PRESENCIAL,
        ubicacion={"ciudad": "Lima", "coordenadas": {"lat": -12.04, "lng": -77.05}},
        fecha_hora_inicio=ahora + timedelta(days=10),
        fecha_hora_fin=ahora + timedelta(days=10, hours=2),
        cupo_maximo=20,
        visibilidad=Visibilidad.PRIVADO,
        estado=EstadoEvento.PUBLICADO,
        requiere_verificacion_documento=True,
    )
    created_events.append((seminario, created))

    reunion, created = await _ensure_event(
        institucion.id,
        admin.id,
        titulo="Reunión Rama Estudiantil IEEE",
        descripcion="Reunión mensual de la rama estudiantil.",
        categoria=CategoriaEvento.REUNION_RAMA_ESTUDIANTIL,
        modalidad=Modalidad.PRESENCIAL,
        ubicacion={"ciudad": "Lima"},
        fecha_hora_inicio=ahora + timedelta(days=2),
        fecha_hora_fin=ahora + timedelta(days=2, hours=1),
        cupo_maximo=15,
        visibilidad=Visibilidad.PRIVADO,
        estado=EstadoEvento.PUBLICADO,
    )
    created_events.append((reunion, created))

    cupo_lleno, created = await _ensure_event(
        institucion.id,
        admin.id,
        titulo="Mentoría 1:1 con egresado (cupo limitado)",
        descripcion="Sesión individual de mentoría — un solo cupo disponible.",
        categoria=CategoriaEvento.OTRO,
        modalidad=Modalidad.VIRTUAL,
        link_virtual="https://meet.example.com/mentoria",
        fecha_hora_inicio=ahora + timedelta(days=5),
        fecha_hora_fin=ahora + timedelta(days=5, hours=1),
        cupo_maximo=1,
        visibilidad=Visibilidad.PUBLICO,
        estado=EstadoEvento.PUBLICADO,
    )
    created_events.append((cupo_lleno, created))

    for event, was_created in created_events:
        status = "creado" if was_created else "ya existía"
        print(f"[seed] evento {status}: {event.titulo!r} (id={event.id})")

    # Llena el único cupo con María (confirmado) y deja a Jorge en espera —
    # así se puede probar la lista de espera desde el frontend sin llenarlo a mano.
    if cupo_lleno.inscritos_actuales == 0:
        _, reg_created = await _ensure_registration(
            maria.id, cupo_lleno.id, EstadoInscripcion.CONFIRMADO
        )
        if reg_created:
            cupo_lleno.inscritos_actuales = 1
            await cupo_lleno.save()
        status = "creado" if reg_created else "ya existía"
        print(f"[seed] registro confirmado {status}: maria.lopez -> {cupo_lleno.titulo!r}")

    _, reg_created = await _ensure_registration(
        jorge.id, cupo_lleno.id, EstadoInscripcion.EN_ESPERA
    )
    if reg_created:
        cupo_lleno.en_espera_actual += 1
        await cupo_lleno.save()
    status = "creado" if reg_created else "ya existía"
    print(f"[seed] registro en_espera {status}: jorge.ramirez -> {cupo_lleno.titulo!r}")


if __name__ == "__main__":
    asyncio.run(main())
