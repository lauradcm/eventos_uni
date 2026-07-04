"""Conexión a MongoDB Atlas (Motor) + inicialización de Beanie."""

import sys

from motor.motor_asyncio import AsyncIOMotorClient

from app.core.config import get_settings

_client: AsyncIOMotorClient | None = None

_MISSING_URI_MSG = (
    "[db] MONGODB_URI no está configurada. Copia backend/.env.example a backend/.env "
    "y pega ahí tu connection string real de MongoDB Atlas (mongodb+srv://...)."
)


def get_client() -> AsyncIOMotorClient | None:
    """Devuelve el cliente Motor, o None si MONGODB_URI todavía no está configurada."""
    global _client
    settings = get_settings()
    if not settings.mongodb_uri:
        return None
    if _client is None:
        _client = AsyncIOMotorClient(settings.mongodb_uri)
    return _client


async def init_db() -> None:
    """Inicializa Beanie registrando los modelos (se agregan a partir de Fase 1).

    Si MONGODB_URI no está configurada, no falla el arranque de la app: solo
    lo deja registrado en logs para que /health lo reporte como desconectado.
    """
    client = get_client()
    if client is None:
        print(_MISSING_URI_MSG, file=sys.stderr)
        return

    from beanie import init_beanie

    from app.models.abuse_report import AbuseReport
    from app.models.attendance_code import AttendanceCode, AttendanceRedeemAttempt
    from app.models.document_verification import DocumentVerification
    from app.models.event import Event
    from app.models.institution import Institution
    from app.models.invalidated_token import InvalidatedToken
    from app.models.notification import Notification
    from app.models.payment_simulated import PaymentSimulated
    from app.models.registration import Registration
    from app.models.review import Review
    from app.models.user import User
    from app.models.verification_code import VerificationCode

    settings = get_settings()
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
            AbuseReport,
        ],
    )


async def ping_db() -> bool:
    """Verifica la conexión real contra Atlas. Da un mensaje claro si falla."""
    settings = get_settings()
    client = get_client()
    if client is None:
        print(_MISSING_URI_MSG, file=sys.stderr)
        return False

    try:
        await client.admin.command("ping")
        return True
    except Exception as exc:  # noqa: BLE001 - queremos un mensaje claro, no un traceback críptico
        print(
            f"[db] No se pudo conectar a MongoDB Atlas (db={settings.mongodb_db_name!r}). "
            "Verifica que backend/.env tenga un MONGODB_URI válido, que el usuario/contraseña "
            "sean correctos y que tu IP esté permitida en Network Access de Atlas "
            f"(en Codespaces, la IP es dinámica: usa 0.0.0.0/0 en desarrollo). Detalle: {exc}",
            file=sys.stderr,
        )
        return False
