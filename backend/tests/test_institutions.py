from app.models.enums import EstadoAprobacion
from app.models.institution import Institution
from app.models.user import User
from tests.conftest import TEST_DOMAIN


def _register_payload(dominio: str = "nueva-uni.edu.pe") -> dict:
    return {
        "nombre": "Nueva Universidad",
        "tipo_institucion": "universidad",
        "identificador_legal": "20123456789",
        "ciudad": "Arequipa",
        "pais": "Perú",
        "descripcion": "Una universidad nueva.",
        "dominios_correo": [dominio],
        "admin_nombres": "Carla",
        "admin_apellidos": "Fundadora",
        "admin_correo": f"admin@{dominio}",
        "admin_password": "password123",
    }


async def test_registro_institucion_queda_pendiente(client):
    response = await client.post("/api/v1/institutions", json=_register_payload())

    assert response.status_code == 201
    body = response.json()
    assert body["institution"]["estado_aprobacion"] == "pendiente"
    assert body["admin"]["rol"] == "admin_institucion"
    assert body["admin"]["institucion_id"] == body["institution"]["id"]

    institution = await Institution.get(body["institution"]["id"])
    assert institution is not None
    admin = await User.get(body["admin"]["id"])
    assert admin is not None
    assert institution.admin_contacto_id == admin.id


async def test_aprobar_institucion(client, super_admin_test, auth_headers):
    register = await client.post("/api/v1/institutions", json=_register_payload("aprobar.edu.pe"))
    institution_id = register.json()["institution"]["id"]

    response = await client.patch(
        f"/api/v1/institutions/{institution_id}/approve",
        headers=auth_headers(super_admin_test),
    )

    assert response.status_code == 200
    body = response.json()
    assert body["estado_aprobacion"] == "aprobado"
    assert body["aprobado_por"] == str(super_admin_test.id)
    assert body["fecha_aprobacion"] is not None


async def test_rechazar_institucion_con_motivo(client, super_admin_test, auth_headers):
    register = await client.post("/api/v1/institutions", json=_register_payload("rechazar.edu.pe"))
    institution_id = register.json()["institution"]["id"]

    response = await client.patch(
        f"/api/v1/institutions/{institution_id}/reject",
        json={"motivo": "Documentación legal incompleta."},
        headers=auth_headers(super_admin_test),
    )

    assert response.status_code == 200
    body = response.json()
    assert body["estado_aprobacion"] == "rechazado"
    assert body["motivo_rechazo"] == "Documentación legal incompleta."

    institution = await Institution.get(institution_id)
    assert institution.estado_aprobacion == EstadoAprobacion.RECHAZADO


async def test_aprobar_institucion_sin_ser_super_admin_falla(
    client, admin_institucion_test, institucion_test, auth_headers
):
    register = await client.post("/api/v1/institutions", json=_register_payload("otra.edu.pe"))
    institution_id = register.json()["institution"]["id"]

    response = await client.patch(
        f"/api/v1/institutions/{institution_id}/approve",
        headers=auth_headers(admin_institucion_test),
    )

    assert response.status_code == 403


async def test_crear_staff_sin_ser_admin_falla(client):
    response = await client.post(
        "/api/v1/institutions/me/staff",
        json={
            "nombres": "Nuevo",
            "apellidos": "Staff",
            "correo": "staff@test.edu.pe",
            "password": "password123",
            "permisos": ["gestionar_asistencia"],
        },
    )

    # Sin Authorization header -> 401 (no autenticado), no 403.
    assert response.status_code == 401


async def test_crear_staff_como_admin_institucion(
    client, admin_institucion_test, institucion_test, auth_headers
):
    response = await client.post(
        "/api/v1/institutions/me/staff",
        json={
            "nombres": "Nuevo",
            "apellidos": "Staff",
            "correo": "staff@test.edu.pe",
            "password": "password123",
            "permisos": ["gestionar_asistencia"],
        },
        headers=auth_headers(admin_institucion_test),
    )

    assert response.status_code == 201
    body = response.json()
    assert body["rol"] == "staff_institucion"
    assert body["permisos"] == ["gestionar_asistencia"]
    assert body["institucion_id"] == str(institucion_test.id)

    listing = await client.get(
        "/api/v1/institutions/me/staff", headers=auth_headers(admin_institucion_test)
    )
    assert listing.status_code == 200
    assert len(listing.json()) == 1


async def test_editar_dominios_de_correo(
    client, admin_institucion_test, institucion_test, auth_headers
):
    response = await client.patch(
        "/api/v1/institutions/me",
        json={"dominios_correo": ["test.edu.pe", "alumno.test.edu.pe"]},
        headers=auth_headers(admin_institucion_test),
    )

    assert response.status_code == 200
    body = response.json()
    assert body["dominios_correo"] == ["test.edu.pe", "alumno.test.edu.pe"]

    institution = await Institution.get(institucion_test.id)
    assert institution.dominios_correo == ["test.edu.pe", "alumno.test.edu.pe"]


async def test_registro_con_dominio_ya_usado_falla(client, institucion_test):
    response = await client.post("/api/v1/institutions", json=_register_payload(TEST_DOMAIN))

    assert response.status_code == 409
    assert response.json()["code"] == "DOMAIN_ALREADY_IN_USE"
