from app.models.enums import TipoVerificationCode
from app.models.verification_code import VerificationCode
from tests.conftest import TEST_DOMAIN


def _register_payload(correo: str) -> dict:
    return {
        "nombres": "Ana",
        "apellidos": "Torres",
        "correo": correo,
        "password": "password123",
    }


async def test_register_publico_no_requiere_otp(client):
    response = await client.post("/api/v1/auth/register", json=_register_payload("ana@gmail.com"))

    assert response.status_code == 201
    body = response.json()
    assert body["requiere_verificacion_correo"] is False
    assert body["user"]["tipo_usuario"] == "publico"
    assert body["user"]["correo_verificado"] is True
    assert body["user"]["institucion_id"] is None
    assert "password_hash" not in body["user"]


async def test_register_universitario_requiere_otp(client, institucion_test):
    correo = f"ana@{TEST_DOMAIN}"
    response = await client.post("/api/v1/auth/register", json=_register_payload(correo))

    assert response.status_code == 201
    body = response.json()
    assert body["requiere_verificacion_correo"] is True
    assert body["user"]["tipo_usuario"] == "universitario"
    assert body["user"]["correo_verificado"] is False
    assert body["user"]["institucion_id"] == str(institucion_test.id)

    codigo_doc = await VerificationCode.find_one(
        VerificationCode.correo == correo,
        VerificationCode.tipo == TipoVerificationCode.VERIFICACION_CORREO,
    )
    assert codigo_doc is not None


async def test_register_correo_duplicado(client):
    payload = _register_payload("dup@gmail.com")
    first = await client.post("/api/v1/auth/register", json=payload)
    assert first.status_code == 201

    second = await client.post("/api/v1/auth/register", json=payload)
    assert second.status_code == 409
    assert second.json()["code"] == "EMAIL_ALREADY_EXISTS"


async def test_verify_email_codigo_correcto(client, institucion_test):
    correo = f"maria@{TEST_DOMAIN}"
    await client.post("/api/v1/auth/register", json=_register_payload(correo))

    codigo_doc = await VerificationCode.find_one(
        VerificationCode.correo == correo,
        VerificationCode.tipo == TipoVerificationCode.VERIFICACION_CORREO,
    )

    response = await client.post(
        "/api/v1/auth/verify-email", json={"correo": correo, "codigo": codigo_doc.codigo}
    )

    assert response.status_code == 200
    me_check = await client.post(
        "/api/v1/auth/login", json={"correo": correo, "password": "password123"}
    )
    assert me_check.status_code == 200


async def test_verify_email_codigo_incorrecto(client, institucion_test):
    correo = f"luis@{TEST_DOMAIN}"
    await client.post("/api/v1/auth/register", json=_register_payload(correo))

    response = await client.post(
        "/api/v1/auth/verify-email", json={"correo": correo, "codigo": "000000"}
    )

    assert response.status_code == 400
    assert response.json()["code"] == "OTP_INVALID"


async def test_login_exitoso(client):
    correo = "login-ok@gmail.com"
    await client.post("/api/v1/auth/register", json=_register_payload(correo))

    response = await client.post(
        "/api/v1/auth/login", json={"correo": correo, "password": "password123"}
    )

    assert response.status_code == 200
    body = response.json()
    assert body["access_token"]
    assert body["refresh_token"]
    assert body["token_type"] == "bearer"


async def test_login_credenciales_invalidas(client):
    correo = "login-bad@gmail.com"
    await client.post("/api/v1/auth/register", json=_register_payload(correo))

    response = await client.post(
        "/api/v1/auth/login", json={"correo": correo, "password": "wrong-password"}
    )

    assert response.status_code == 401
    assert response.json()["code"] == "INVALID_CREDENTIALS"


async def test_refresh_token_valido(client):
    correo = "refresh-ok@gmail.com"
    await client.post("/api/v1/auth/register", json=_register_payload(correo))
    login = await client.post(
        "/api/v1/auth/login", json={"correo": correo, "password": "password123"}
    )
    refresh_token = login.json()["refresh_token"]

    response = await client.post("/api/v1/auth/refresh", json={"refresh_token": refresh_token})

    assert response.status_code == 200
    assert response.json()["access_token"]


async def test_refresh_token_invalido(client):
    response = await client.post(
        "/api/v1/auth/refresh", json={"refresh_token": "esto-no-es-un-jwt-valido"}
    )

    assert response.status_code == 401
