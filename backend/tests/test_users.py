from app.models.enums import EstadoCuenta
from app.models.user import User
from tests.conftest import TEST_DOMAIN


async def test_alta_manual_de_usuario(
    client, admin_institucion_test, institucion_test, auth_headers
):
    response = await client.post(
        "/api/v1/users",
        json={
            "nombres": "Nuevo",
            "apellidos": "Estudiante",
            "correo": f"nuevo@{TEST_DOMAIN}",
            "password": "password123",
            "rol": "estudiante",
        },
        headers=auth_headers(admin_institucion_test),
    )

    assert response.status_code == 201
    body = response.json()
    assert body["rol"] == "estudiante"
    assert body["institucion_id"] == str(institucion_test.id)
    assert body["correo_verificado"] is True


async def test_alta_manual_rechaza_rol_no_permitido(
    client, admin_institucion_test, institucion_test, auth_headers
):
    response = await client.post(
        "/api/v1/users",
        json={
            "nombres": "Falso",
            "apellidos": "Admin",
            "correo": f"falso-admin@{TEST_DOMAIN}",
            "password": "password123",
            "rol": "admin_institucion",
        },
        headers=auth_headers(admin_institucion_test),
    )

    assert response.status_code == 400
    assert response.json()["code"] == "ROL_NO_PERMITIDO"


async def test_listar_usuarios_con_filtros(
    client, admin_institucion_test, institucion_test, estudiante_test, auth_headers
):
    response = await client.get(
        "/api/v1/users",
        params={"rol": "estudiante", "q": "estudiante"},
        headers=auth_headers(admin_institucion_test),
    )

    assert response.status_code == 200
    body = response.json()
    assert any(u["id"] == str(estudiante_test.id) for u in body)


async def test_suspender_usuario(client, admin_institucion_test, estudiante_test, auth_headers):
    response = await client.patch(
        f"/api/v1/users/{estudiante_test.id}/suspend",
        headers=auth_headers(admin_institucion_test),
    )

    assert response.status_code == 200
    assert response.json()["estado_cuenta"] == "suspendido"

    user = await User.get(estudiante_test.id)
    assert user.estado_cuenta == EstadoCuenta.SUSPENDIDO


async def test_editar_perfil_propio(client, estudiante_test, auth_headers):
    response = await client.patch(
        "/api/v1/users/me",
        json={"carrera": "Ingeniería de Software", "ciclo_o_semestre": "5"},
        headers=auth_headers(estudiante_test),
    )

    assert response.status_code == 200
    body = response.json()
    assert body["carrera"] == "Ingeniería de Software"
    assert body["ciclo_o_semestre"] == "5"


async def test_cambiar_password_incorrecta(client, estudiante_test, auth_headers):
    response = await client.post(
        "/api/v1/users/me/change-password",
        json={"password_actual": "password-incorrecta", "password_nueva": "nuevapassword123"},
        headers=auth_headers(estudiante_test),
    )

    assert response.status_code == 401
    assert response.json()["code"] == "INVALID_CREDENTIALS"


async def test_cambiar_password_correcta_y_login(client, estudiante_test, auth_headers):
    response = await client.post(
        "/api/v1/users/me/change-password",
        json={"password_actual": "password123", "password_nueva": "nuevapassword123"},
        headers=auth_headers(estudiante_test),
    )
    assert response.status_code == 204

    login = await client.post(
        "/api/v1/auth/login",
        json={"correo": estudiante_test.correo, "password": "nuevapassword123"},
    )
    assert login.status_code == 200


async def test_eliminar_cuenta_y_no_poder_loguear(client, estudiante_test, auth_headers):
    response = await client.delete("/api/v1/users/me", headers=auth_headers(estudiante_test))
    assert response.status_code == 204

    login = await client.post(
        "/api/v1/auth/login",
        json={"correo": estudiante_test.correo, "password": "password123"},
    )
    assert login.status_code == 401
    assert login.json()["code"] == "ACCOUNT_NOT_ACTIVE"

    # El access token que ya tenía tampoco debería servir para nada más.
    me = await client.get("/api/v1/users/me", headers=auth_headers(estudiante_test))
    assert me.status_code == 401
