"""Seed de asistencia/reseñas/notificaciones (Fases 7-9) — usa la institución
`test.edu.pe`, los usuarios de `seed_identity.py` y los eventos de
`seed_events.py`.

Llama a los SERVICIOS reales (`attendance_service`, `review_service`,
`verification_service`) en vez de insertar documentos a mano, para que los
efectos secundarios (contadores, notificaciones) queden exactamente igual que
si un usuario real hubiera hecho estas acciones desde la app.

Idempotente: cada paso revisa el estado existente antes de repetir la acción.

Uso (desde `backend/`, con el venv activo):
    .venv/bin/python scripts/seed_engagement.py
"""

import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from beanie import init_beanie  # noqa: E402
from motor.motor_asyncio import AsyncIOMotorClient  # noqa: E402

from app.core.config import get_settings  # noqa: E402
from app.models.attendance_code import AttendanceCode, AttendanceRedeemAttempt  # noqa: E402
from app.models.document_verification import DocumentVerification  # noqa: E402
from app.models.enums import (  # noqa: E402
    EstadoAsistencia,
    ResultadoVerificacion,
    Rol,
    TipoDocumento,
    TipoUsuario,
)
from app.models.event import Event  # noqa: E402
from app.models.institution import Institution  # noqa: E402
from app.models.invalidated_token import InvalidatedToken  # noqa: E402
from app.models.notification import Notification  # noqa: E402
from app.models.payment_simulated import PaymentSimulated  # noqa: E402
from app.models.registration import Registration  # noqa: E402
from app.models.review import Review  # noqa: E402
from app.models.user import User  # noqa: E402
from app.models.verification_code import VerificationCode  # noqa: E402
from app.schemas.attendance import ActivateAttendanceCodeRequest  # noqa: E402
from app.schemas.registration import CreateRegistrationRequest  # noqa: E402
from app.schemas.review import CreateReviewRequest  # noqa: E402
from app.services import (  # noqa: E402
    attendance_service,
    registration_service,
    review_service,
    verification_service,
)

SEED_DOMAIN = "test.edu.pe"


async def _ensure_registered(user: User, event: Event) -> Registration:
    existing = await Registration.find_one(
        Registration.usuario_id == user.id,
        Registration.evento_id == event.id,
        Registration.activa == True,  # noqa: E712
    )
    if existing is not None:
        return existing
    public = await registration_service.register_to_event(
        user, str(event.id), CreateRegistrationRequest()
    )
    print(f"[seed] inscripción creada: {user.correo} -> {event.titulo!r}")
    return await Registration.get(public.id)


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
            AttendanceCode,
            AttendanceRedeemAttempt,
            Review,
            Notification,
        ],
    )

    institucion = await Institution.find_one(Institution.dominios_correo == SEED_DOMAIN)
    if institucion is None:
        raise SystemExit(f"No existe institución {SEED_DOMAIN!r}. Corre seed.py primero.")

    admin = await User.find_one(User.correo == f"admin@{SEED_DOMAIN}")
    maria = await User.find_one(User.correo == f"maria.lopez@{SEED_DOMAIN}")
    jorge = await User.find_one(User.correo == f"jorge.ramirez@{SEED_DOMAIN}")
    karla = await User.find_one(User.correo == f"karla.mendoza@{SEED_DOMAIN}")
    diego = await User.find_one(User.correo == "diego.torres.publico@gmail.com")
    if None in (admin, maria, jorge, karla, diego):
        raise SystemExit("Faltan usuarios de seed_identity.py. Corre ese script primero.")

    taller = await Event.find_one(
        Event.institucion_id == institucion.id, Event.titulo == "Taller de React Native"
    )
    if taller is None:
        raise SystemExit(
            "No existe el evento 'Taller de React Native'. Corre seed_events.py primero."
        )

    # 1. Inscribe a los 4 estudiantes (Taller no requiere verificación de
    #    documento, así que karla -pendiente_revision- también puede).
    reg_maria = await _ensure_registered(maria, taller)
    reg_jorge = await _ensure_registered(jorge, taller)
    reg_karla = await _ensure_registered(karla, taller)
    reg_diego = await _ensure_registered(diego, taller)

    # 2. Activa un código de asistencia real (ventana de 3h desde ahora —
    #    dispara notificación `codigo_habilitado` a los 4 inscritos activos).
    active_code = await AttendanceCode.find_one(
        AttendanceCode.evento_id == taller.id,
        AttendanceCode.activo == True,  # noqa: E712
    )
    if active_code is None:
        code_public = await attendance_service.activate_code(
            admin, str(taller.id), ActivateAttendanceCodeRequest(duracion_minutos=180)
        )
        active_code = await AttendanceCode.get(code_public.id)
        print(f"[seed] código de asistencia activado: {active_code.codigo!r} (Taller React Native)")
    else:
        print(f"[seed] código de asistencia ya activo: {active_code.codigo!r}")

    # 3. María canjea el código real (estado_asistencia=asistio, método=código).
    reg_maria = await Registration.get(reg_maria.id)
    if reg_maria.estado_asistencia != EstadoAsistencia.ASISTIO:
        await attendance_service.redeem_code(maria, str(reg_maria.id), active_code.codigo)
        print("[seed] maria.lopez canjeó el código -> asistio")
    else:
        print("[seed] maria.lopez ya tenía asistio")

    # 4. Jorge y Diego marcados asistio manualmente (auditoría validado_por=admin).
    for user, reg in ((jorge, reg_jorge), (diego, reg_diego)):
        reg = await Registration.get(reg.id)
        if reg.estado_asistencia != EstadoAsistencia.ASISTIO:
            await attendance_service.mark_attendance_manual(admin, str(reg.id), True)
            print(f"[seed] {user.correo} marcado manualmente -> asistio")
        else:
            print(f"[seed] {user.correo} ya tenía asistio")

    # 5. Karla marcada no_asistio manualmente.
    reg_karla = await Registration.get(reg_karla.id)
    if reg_karla.estado_asistencia != EstadoAsistencia.NO_ASISTIO:
        await attendance_service.mark_attendance_manual(admin, str(reg_karla.id), False)
        print("[seed] karla.mendoza marcada manualmente -> no_asistio")
    else:
        print("[seed] karla.mendoza ya tenía no_asistio")

    # 6. 3 reseñas con calificaciones distintas (los 3 asistieron de verdad).
    reviews = [
        (maria, 5, "Excelente taller, muy práctico."),
        (jorge, 4, "Muy bueno, me hubiera gustado más tiempo de práctica."),
        (diego, 3, "Buen contenido pero el audio virtual falló un rato."),
    ]
    for user, calificacion, comentario in reviews:
        existing_review = await Review.find_one(
            Review.usuario_id == user.id, Review.evento_id == taller.id
        )
        if existing_review is not None:
            print(
                f"[seed] reseña ya existía: {user.correo} "
                f"({existing_review.calificacion}/5 estrellas)"
            )
            continue
        data = CreateReviewRequest(calificacion=calificacion, comentario=comentario)
        await review_service.create_review(user, str(taller.id), data)
        print(f"[seed] reseña creada: {user.correo} ({calificacion}/5 estrellas)")

    taller = await Event.get(taller.id)
    print(
        f"[seed] Taller de React Native — calificacion_promedio={taller.calificacion_promedio} "
        f"total_resenas={taller.total_resenas}"
    )

    # 7. Notificación real de "resultado de verificación": nuevo estudiante
    #    cuyo documento (texto plano == su propio nombre) el mock OCR aprueba
    #    automáticamente -> dispara la notificación sin tocar el
    #    pendiente_revision de karla (ese sigue disponible para probar la
    #    cola de revisión, como pidió el Prompt 1).
    luis = await User.find_one(User.correo == f"luis.fernandez@{SEED_DOMAIN}")
    if luis is None:
        from app.core.security import hash_password

        luis = await User(
            nombres="Luis",
            apellidos="Fernandez",
            correo=f"luis.fernandez@{SEED_DOMAIN}",
            password_hash=hash_password("password123"),
            tipo_usuario=TipoUsuario.UNIVERSITARIO,
            rol=Rol.ESTUDIANTE,
            institucion_id=institucion.id,
            correo_verificado=True,
        ).insert()
        print(f"[seed] estudiante creado: {luis.correo}")
    else:
        print(f"[seed] estudiante ya existía: {luis.correo}")

    existing_doc = await DocumentVerification.find_one(DocumentVerification.usuario_id == luis.id)
    if existing_doc is None or existing_doc.resultado != ResultadoVerificacion.APROBADO_AUTOMATICO:
        await verification_service.submit_document(
            luis, TipoDocumento.CARNET_UNIVERSITARIO, b"Luis Fernandez", "carnet.txt"
        )
        print("[seed] documento de luis.fernandez aprobado automáticamente (dispara notificación)")
    else:
        print("[seed] documento de luis.fernandez ya estaba aprobado_automatico")

    total_notifications = await Notification.find_all().count()
    print(f"[seed] total de notificaciones en la colección: {total_notifications}")


if __name__ == "__main__":
    asyncio.run(main())
