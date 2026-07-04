from datetime import timedelta

from app.core.time import utcnow
from app.models.attendance_code import AttendanceCode
from app.models.registration import Registration


async def _register(client, event, user, auth_headers):
    response = await client.post(
        f"/api/v1/events/{event.id}/register", json={}, headers=auth_headers(user)
    )
    assert response.status_code == 201
    return response.json()


async def test_activar_codigo(client, admin_institucion_test, evento_test, auth_headers):
    response = await client.post(
        f"/api/v1/events/{evento_test.id}/attendance-code/activate",
        json={"duracion_minutos": 15},
        headers=auth_headers(admin_institucion_test),
    )

    assert response.status_code == 200
    body = response.json()
    assert len(body["codigo"]) == 6
    assert body["activo"] is True


async def test_canjear_codigo_dentro_de_ventana(
    client, admin_institucion_test, estudiante_test, evento_test, auth_headers
):
    registration = await _register(client, evento_test, estudiante_test, auth_headers)

    activate = await client.post(
        f"/api/v1/events/{evento_test.id}/attendance-code/activate",
        json={"duracion_minutos": 15},
        headers=auth_headers(admin_institucion_test),
    )
    codigo = activate.json()["codigo"]

    response = await client.post(
        f"/api/v1/registrations/{registration['id']}/check-in-code",
        json={"codigo": codigo},
        headers=auth_headers(estudiante_test),
    )

    assert response.status_code == 200
    body = response.json()
    assert body["estado_asistencia"] == "asistio"
    assert body["metodo_validacion"] == "codigo"
    assert body["fecha_checkin"] is not None


async def test_canjear_codigo_fuera_de_ventana(
    client, admin_institucion_test, estudiante_test, evento_test, auth_headers
):
    registration = await _register(client, evento_test, estudiante_test, auth_headers)

    # Código ya vencido, insertado directo (bypass del service) para simular
    # que la ventana de validez ya pasó.
    vencido = utcnow() - timedelta(minutes=30)
    await AttendanceCode(
        evento_id=evento_test.id,
        codigo="EXPRD1",
        activado_por=admin_institucion_test.id,
        fecha_hora_inicio_validez=vencido - timedelta(minutes=15),
        fecha_hora_fin_validez=vencido,
        activo=True,
    ).insert()

    response = await client.post(
        f"/api/v1/registrations/{registration['id']}/check-in-code",
        json={"codigo": "EXPRD1"},
        headers=auth_headers(estudiante_test),
    )

    assert response.status_code == 409
    assert response.json()["code"] == "NO_ACTIVE_CODE"


async def test_canjear_sin_inscripcion_previa_falla(
    client, admin_institucion_test, estudiante_test, evento_test, auth_headers
):
    activate = await client.post(
        f"/api/v1/events/{evento_test.id}/attendance-code/activate",
        json={"duracion_minutos": 15},
        headers=auth_headers(admin_institucion_test),
    )
    codigo = activate.json()["codigo"]

    # `estudiante_test` nunca se inscribió a `evento_test`, así que no hay
    # ninguna `Registration` con su id — probamos contra un id inventado.
    fake_registration_id = str(admin_institucion_test.id)[:-1] + "0"

    response = await client.post(
        f"/api/v1/registrations/{fake_registration_id}/check-in-code",
        json={"codigo": codigo},
        headers=auth_headers(estudiante_test),
    )

    assert response.status_code in (403, 404)


async def test_doble_canje_falla(
    client, admin_institucion_test, estudiante_test, evento_test, auth_headers
):
    registration = await _register(client, evento_test, estudiante_test, auth_headers)
    activate = await client.post(
        f"/api/v1/events/{evento_test.id}/attendance-code/activate",
        json={"duracion_minutos": 15},
        headers=auth_headers(admin_institucion_test),
    )
    codigo = activate.json()["codigo"]

    first = await client.post(
        f"/api/v1/registrations/{registration['id']}/check-in-code",
        json={"codigo": codigo},
        headers=auth_headers(estudiante_test),
    )
    assert first.status_code == 200

    second = await client.post(
        f"/api/v1/registrations/{registration['id']}/check-in-code",
        json={"codigo": codigo},
        headers=auth_headers(estudiante_test),
    )
    assert second.status_code == 409
    assert second.json()["code"] == "ALREADY_CHECKED_IN"


async def test_marcado_manual_queda_auditado(
    client, admin_institucion_test, estudiante_test, evento_test, auth_headers
):
    registration = await _register(client, evento_test, estudiante_test, auth_headers)

    response = await client.patch(
        f"/api/v1/registrations/{registration['id']}/mark-attendance",
        json={"asistio": True},
        headers=auth_headers(admin_institucion_test),
    )

    assert response.status_code == 200
    body = response.json()
    assert body["estado_asistencia"] == "asistio"
    assert body["metodo_validacion"] == "manual"
    assert body["validado_por"] == str(admin_institucion_test.id)

    stored = await Registration.get(registration["id"])
    assert stored.validado_por == admin_institucion_test.id
