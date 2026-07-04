import asyncio
from datetime import timedelta

from app.core.security import hash_password
from app.core.time import utcnow
from app.models.enums import (
    CategoriaEvento,
    DocumentoVerificado,
    EstadoEvento,
    Modalidad,
    Rol,
    TipoUsuario,
    Visibilidad,
)
from app.models.event import Event
from app.models.user import User
from tests.conftest import TEST_DOMAIN


async def _make_event(institucion_test, admin_institucion_test, **overrides) -> Event:
    fields = {
        "institucion_id": institucion_test.id,
        "creado_por": admin_institucion_test.id,
        "titulo": "Evento con cupo",
        "descripcion": "Descripción.",
        "categoria": CategoriaEvento.TALLER,
        "modalidad": Modalidad.VIRTUAL,
        "fecha_hora_inicio": utcnow() + timedelta(days=2),
        "fecha_hora_fin": utcnow() + timedelta(days=2, hours=1),
        "visibilidad": Visibilidad.PUBLICO,
        "estado": EstadoEvento.PUBLICADO,
    }
    fields.update(overrides)
    return await Event(**fields).insert()


async def test_inscripcion_confirmada_con_cupo_disponible(
    client, institucion_test, admin_institucion_test, estudiante_test, auth_headers
):
    event = await _make_event(institucion_test, admin_institucion_test, cupo_maximo=5)

    response = await client.post(
        f"/api/v1/events/{event.id}/register", json={}, headers=auth_headers(estudiante_test)
    )

    assert response.status_code == 201
    body = response.json()
    assert body["estado_inscripcion"] == "confirmado"
    assert body["requiere_pago"] is False

    updated = await Event.get(event.id)
    assert updated.inscritos_actuales == 1


async def test_inscripcion_en_espera_sin_cupo(
    client, institucion_test, admin_institucion_test, estudiante_test, auth_headers
):
    event = await _make_event(institucion_test, admin_institucion_test, cupo_maximo=0)

    response = await client.post(
        f"/api/v1/events/{event.id}/register", json={}, headers=auth_headers(estudiante_test)
    )

    assert response.status_code == 201
    assert response.json()["estado_inscripcion"] == "en_espera"

    updated = await Event.get(event.id)
    assert updated.en_espera_actual == 1
    assert updated.inscritos_actuales == 0


async def test_rechaza_inscripcion_sin_documento_verificado_no_es_espera(
    client, institucion_test, admin_institucion_test, estudiante_test, auth_headers
):
    estudiante_test.documento_verificado = DocumentoVerificado.PENDIENTE
    await estudiante_test.save()
    event = await _make_event(
        institucion_test,
        admin_institucion_test,
        cupo_maximo=5,
        requiere_verificacion_documento=True,
    )

    response = await client.post(
        f"/api/v1/events/{event.id}/register", json={}, headers=auth_headers(estudiante_test)
    )

    assert response.status_code == 403
    assert response.json()["code"] == "DOCUMENT_VERIFICATION_REQUIRED"

    updated = await Event.get(event.id)
    assert updated.inscritos_actuales == 0
    assert updated.en_espera_actual == 0


async def test_cancelar_confirmado_promueve_primero_en_espera(
    client, institucion_test, admin_institucion_test, estudiante_test, auth_headers
):
    event = await _make_event(institucion_test, admin_institucion_test, cupo_maximo=1)

    segundo = await User(
        nombres="Segundo",
        apellidos="Estudiante",
        correo=f"segundo@{TEST_DOMAIN}",
        password_hash=hash_password("password123"),
        tipo_usuario=TipoUsuario.UNIVERSITARIO,
        rol=Rol.ESTUDIANTE,
        institucion_id=institucion_test.id,
        correo_verificado=True,
    ).insert()

    primero_resp = await client.post(
        f"/api/v1/events/{event.id}/register", json={}, headers=auth_headers(estudiante_test)
    )
    assert primero_resp.json()["estado_inscripcion"] == "confirmado"

    segundo_resp = await client.post(
        f"/api/v1/events/{event.id}/register", json={}, headers=auth_headers(segundo)
    )
    assert segundo_resp.json()["estado_inscripcion"] == "en_espera"

    primero_id = primero_resp.json()["id"]
    cancel = await client.delete(
        f"/api/v1/registrations/{primero_id}", headers=auth_headers(estudiante_test)
    )
    assert cancel.status_code == 200
    assert cancel.json()["estado_inscripcion"] == "cancelado"

    segundo_registrations = await client.get(
        "/api/v1/registrations/me", headers=auth_headers(segundo)
    )
    assert segundo_registrations.json()[0]["estado_inscripcion"] == "confirmado"

    updated = await Event.get(event.id)
    assert updated.inscritos_actuales == 1
    assert updated.en_espera_actual == 0


async def test_cancelar_en_espera_no_promueve_a_nadie(
    client, institucion_test, admin_institucion_test, estudiante_test, auth_headers
):
    event = await _make_event(institucion_test, admin_institucion_test, cupo_maximo=0)

    response = await client.post(
        f"/api/v1/events/{event.id}/register", json={}, headers=auth_headers(estudiante_test)
    )
    reg_id = response.json()["id"]

    cancel = await client.delete(
        f"/api/v1/registrations/{reg_id}", headers=auth_headers(estudiante_test)
    )
    assert cancel.status_code == 200

    updated = await Event.get(event.id)
    assert updated.en_espera_actual == 0
    assert updated.inscritos_actuales == 0


async def test_concurrencia_cupo_uno_no_hay_overbooking(
    client, institucion_test, admin_institucion_test, auth_headers
):
    """Test OBLIGATORIO de concurrencia: N registros simultáneos a un evento
    con cupo=1 — solo uno debe quedar `confirmado`. Se repite varias veces
    en el mismo test (además de correrse el archivo completo varias veces
    desde la CLI) para descartar que el resultado sea intermitente.
    """
    N = 8

    for intento in range(3):
        event = await _make_event(institucion_test, admin_institucion_test, cupo_maximo=1)

        usuarios = []
        for i in range(N):
            usuario = await User(
                nombres=f"Concurrente{i}",
                apellidos="Test",
                correo=f"concurrente-{intento}-{i}@{TEST_DOMAIN}",
                password_hash=hash_password("password123"),
                tipo_usuario=TipoUsuario.UNIVERSITARIO,
                rol=Rol.ESTUDIANTE,
                institucion_id=institucion_test.id,
                correo_verificado=True,
            ).insert()
            usuarios.append(usuario)

        async def _register(usuario):
            return await client.post(
                f"/api/v1/events/{event.id}/register", json={}, headers=auth_headers(usuario)
            )

        responses = await asyncio.gather(*[_register(u) for u in usuarios])
        estados = [r.json()["estado_inscripcion"] for r in responses]
        confirmados = [e for e in estados if e == "confirmado"]
        en_espera = [e for e in estados if e == "en_espera"]

        assert all(r.status_code == 201 for r in responses), [r.text for r in responses]
        assert len(confirmados) == 1, (
            f"intento {intento}: se esperaba exactamente 1 confirmado, hubo "
            f"{len(confirmados)} (overbooking!)"
        )
        assert len(en_espera) == N - 1

        updated = await Event.get(event.id)
        assert updated.inscritos_actuales == 1
        assert updated.en_espera_actual == N - 1
