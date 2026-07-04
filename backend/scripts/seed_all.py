"""Orquesta TODOS los seeds del proyecto en orden, de forma idempotente:
`seed.py` -> `seed_identity.py` -> `seed_events.py` -> `seed_engagement.py`,
más los `abuse_reports` de prueba de esta fase (11-12).

Cada script hijo llama a su propio `init_beanie()` (con su propio
`AsyncIOMotorClient`) — llamarlo varias veces en el mismo proceso es
inofensivo: cada vez rebinda los mismos modelos a un cliente nuevo apuntando
a la MISMA base de datos real, así que el efecto neto es el correcto. Se
prefirió reusar los scripts existentes tal cual (importándolos y llamando a
su `main()`) en vez de reescribir su lógica acá, para no duplicarla.

Uso (desde `backend/`, con el venv activo):
    .venv/bin/python scripts/seed_all.py
"""

import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import seed  # noqa: E402
import seed_engagement  # noqa: E402
import seed_events  # noqa: E402
import seed_identity  # noqa: E402
from beanie import init_beanie  # noqa: E402
from motor.motor_asyncio import AsyncIOMotorClient  # noqa: E402

from app.core.config import get_settings  # noqa: E402
from app.models.abuse_report import AbuseReport  # noqa: E402
from app.models.enums import EstadoAbuseReport, TipoEntidadReportada  # noqa: E402
from app.models.event import Event  # noqa: E402
from app.models.institution import Institution  # noqa: E402
from app.models.review import Review  # noqa: E402
from app.models.user import User  # noqa: E402

SEED_DOMAIN = "test.edu.pe"


async def _seed_abuse_reports() -> None:
    institucion = await Institution.find_one(Institution.dominios_correo == SEED_DOMAIN)
    super_admin = await User.find_one(User.correo == "super-admin@unieventos.app")
    karla = await User.find_one(User.correo == f"karla.mendoza@{SEED_DOMAIN}")
    if institucion is None or super_admin is None or karla is None:
        raise SystemExit("Faltan datos base — corre seed.py/seed_identity.py primero.")

    diego_review = await Review.find_one(
        Review.evento_id
        == (
            await Event.find_one(
                Event.institucion_id == institucion.id, Event.titulo == "Taller de React Native"
            )
        ).id,
        Review.calificacion == 3,
    )
    hackathon = await Event.find_one(
        Event.institucion_id == institucion.id, Event.titulo == "Hackathon UniEventos 2026"
    )
    if diego_review is None or hackathon is None:
        raise SystemExit("Faltan la reseña de Diego o el Hackathon — corre los seeds previos.")

    report_resena = await AbuseReport.find_one(
        AbuseReport.tipo_entidad_reportada == TipoEntidadReportada.RESENA,
        AbuseReport.entidad_id == diego_review.id,
    )
    if report_resena is None:
        report_resena = await AbuseReport(
            reportado_por=karla.id,
            tipo_entidad_reportada=TipoEntidadReportada.RESENA,
            entidad_id=diego_review.id,
            motivo="Comentario poco constructivo, pero no ofensivo.",
        ).insert()
        print(f"[seed] abuse_report creado (reseña): {report_resena.id}")
    else:
        print(f"[seed] abuse_report ya existía (reseña): {report_resena.id}")

    if report_resena.estado == EstadoAbuseReport.PENDIENTE:
        report_resena.estado = EstadoAbuseReport.REVISADO_INVALIDO
        report_resena.revisado_por = super_admin.id
        await report_resena.save()
        print("[seed] abuse_report de reseña resuelto por super_admin: revisado_invalido")
    else:
        print(f"[seed] abuse_report de reseña ya estaba resuelto: {report_resena.estado}")

    report_evento = await AbuseReport.find_one(
        AbuseReport.tipo_entidad_reportada == TipoEntidadReportada.EVENTO,
        AbuseReport.entidad_id == hackathon.id,
    )
    if report_evento is None:
        report_evento = await AbuseReport(
            reportado_por=karla.id,
            tipo_entidad_reportada=TipoEntidadReportada.EVENTO,
            entidad_id=hackathon.id,
            motivo="El precio simulado no coincide con lo anunciado en redes.",
        ).insert()
        print(f"[seed] abuse_report creado (evento, queda pendiente): {report_evento.id}")
    else:
        print(
            f"[seed] abuse_report ya existía (evento): {report_evento.id} ({report_evento.estado})"
        )


async def main() -> None:
    print("=== 1/5 seed.py (institución + super_admin + admin) ===")
    await seed.main()
    print("=== 2/5 seed_identity.py (staff + estudiantes + público) ===")
    await seed_identity.main()
    print("=== 3/5 seed_events.py (eventos + inscripciones) ===")
    await seed_events.main()
    print("=== 4/5 seed_engagement.py (asistencia + reseñas + notificaciones) ===")
    await seed_engagement.main()

    print("=== 5/5 abuse_reports (Fase 11) ===")
    settings = get_settings()
    client = AsyncIOMotorClient(settings.mongodb_uri)
    await init_beanie(
        database=client[settings.mongodb_db_name],
        document_models=[User, Institution, Event, Review, AbuseReport],
    )
    await _seed_abuse_reports()

    print("=== seed_all.py: listo ===")


if __name__ == "__main__":
    asyncio.run(main())
