import pytest
from beanie import init_beanie
from httpx import ASGITransport, AsyncClient
from motor.motor_asyncio import AsyncIOMotorClient

from app.core.config import get_settings
from app.core.security import create_access_token, hash_password
from app.main import app
from app.models.abuse_report import AbuseReport
from app.models.attendance_code import AttendanceCode, AttendanceRedeemAttempt
from app.models.document_verification import DocumentVerification
from app.models.enums import (
    CategoriaEvento,
    EstadoAprobacion,
    EstadoEvento,
    Modalidad,
    Rol,
    TipoInstitucion,
    TipoUsuario,
    Visibilidad,
)
from app.models.event import Event
from app.models.institution import Institution
from app.models.invalidated_token import InvalidatedToken
from app.models.notification import Notification
from app.models.payment_simulated import PaymentSimulated
from app.models.registration import Registration
from app.models.review import Review
from app.models.user import User
from app.models.verification_code import VerificationCode

TEST_DOMAIN = "test.edu.pe"


@pytest.fixture(scope="session", autouse=True)
async def _test_db():
    """Inicializa Beanie contra una base de datos de test dedicada (no la de dev/seed).

    El cliente de test client no dispara el lifespan de la app (httpx +
    ASGITransport no lo hace), así que Beanie se inicializa acá directamente.
    Se usa `<db>_test` en el mismo cluster de Atlas configurado en `.env` para
    no mezclar datos de test con los del seed de desarrollo, y se borra al
    terminar la sesión.
    """
    settings = get_settings()
    if not settings.mongodb_uri:
        pytest.skip("MONGODB_URI no configurada; los tests de auth requieren Mongo Atlas.")

    db_name = f"{settings.mongodb_db_name}_test"
    client = AsyncIOMotorClient(settings.mongodb_uri)
    await init_beanie(
        database=client[db_name],
        document_models=[
            User,
            VerificationCode,
            Institution,
            InvalidatedToken,
            DocumentVerification,
            Event,
            Registration,
            PaymentSimulated,
            Review,
            AttendanceCode,
            AttendanceRedeemAttempt,
            Notification,
            AbuseReport,
        ],
    )
    yield
    await client.drop_database(db_name)
    client.close()


@pytest.fixture(autouse=True)
async def _clean_collections():
    yield
    await User.find_all().delete()
    await VerificationCode.find_all().delete()
    await Institution.find_all().delete()
    await InvalidatedToken.find_all().delete()
    await DocumentVerification.find_all().delete()
    await Event.find_all().delete()
    await Registration.find_all().delete()
    await PaymentSimulated.find_all().delete()
    await Review.find_all().delete()
    await AttendanceCode.find_all().delete()
    await AttendanceRedeemAttempt.find_all().delete()
    await Notification.find_all().delete()
    await AbuseReport.find_all().delete()


@pytest.fixture
async def admin_institucion_test() -> User:
    return await User(
        nombres="Admin",
        apellidos="Prueba",
        correo="admin-institucion-test@test.edu.pe",
        password_hash=hash_password("password123"),
        tipo_usuario=TipoUsuario.UNIVERSITARIO,
        rol=Rol.ADMIN_INSTITUCION,
        correo_verificado=True,
    ).insert()


@pytest.fixture
async def institucion_test(admin_institucion_test: User) -> Institution:
    institution = await Institution(
        nombre="Universidad de Prueba (tests)",
        tipo_institucion=TipoInstitucion.UNIVERSIDAD,
        identificador_legal="TEST-00000000",
        ciudad="Lima",
        pais="Perú",
        dominios_correo=[TEST_DOMAIN],
        admin_contacto_id=admin_institucion_test.id,
        estado_aprobacion=EstadoAprobacion.APROBADO,
    ).insert()
    admin_institucion_test.institucion_id = institution.id
    await admin_institucion_test.save()
    return institution


@pytest.fixture
async def estudiante_test(institucion_test: Institution) -> User:
    return await User(
        nombres="Estudiante",
        apellidos="Prueba",
        correo="estudiante-test@test.edu.pe",
        password_hash=hash_password("password123"),
        tipo_usuario=TipoUsuario.UNIVERSITARIO,
        rol=Rol.ESTUDIANTE,
        institucion_id=institucion_test.id,
        correo_verificado=True,
    ).insert()


@pytest.fixture
async def evento_test(institucion_test: Institution, admin_institucion_test: User) -> Event:
    from datetime import timedelta

    from app.core.time import utcnow

    return await Event(
        institucion_id=institucion_test.id,
        creado_por=admin_institucion_test.id,
        titulo="Evento de prueba",
        descripcion="Un evento para tests.",
        categoria=CategoriaEvento.CONFERENCIA,
        modalidad=Modalidad.VIRTUAL,
        fecha_hora_inicio=utcnow() + timedelta(days=1),
        fecha_hora_fin=utcnow() + timedelta(days=1, hours=2),
        visibilidad=Visibilidad.PUBLICO,
        estado=EstadoEvento.PUBLICADO,
    ).insert()


@pytest.fixture
async def super_admin_test() -> User:
    return await User(
        nombres="Super",
        apellidos="Admin",
        correo="super-admin-test@unieventos.app",
        password_hash=hash_password("password123"),
        tipo_usuario=TipoUsuario.PUBLICO,
        rol=Rol.SUPER_ADMIN,
        correo_verificado=True,
    ).insert()


@pytest.fixture
def auth_headers():
    def _make(user: User) -> dict[str, str]:
        token = create_access_token(str(user.id))
        return {"Authorization": f"Bearer {token}"}

    return _make


@pytest.fixture
async def client():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac
