from datetime import timedelta

from app.core.time import utcnow
from app.models.enums import EstadoAprobacion, EstadoEvento, Rol, TipoInstitucion, TipoUsuario
from app.models.event import Event
from app.models.institution import Institution
from app.models.user import User


def _event_payload(**overrides) -> dict:
    payload = {
        "titulo": "Hackathon UniEventos",
        "descripcion": "48 horas de código.",
        "categoria": "hackathon",
        "modalidad": "presencial",
        "ubicacion": {"ciudad": "Lima", "coordenadas": {"lat": -12.05, "lng": -77.03}},
        "fecha_hora_inicio": (utcnow() + timedelta(days=5)).isoformat(),
        "fecha_hora_fin": (utcnow() + timedelta(days=5, hours=6)).isoformat(),
        "visibilidad": "publico",
    }
    payload.update(overrides)
    return payload


async def test_crear_evento_queda_en_borrador(
    client, admin_institucion_test, institucion_test, auth_headers
):
    response = await client.post(
        "/api/v1/events", json=_event_payload(), headers=auth_headers(admin_institucion_test)
    )

    assert response.status_code == 201
    body = response.json()
    assert body["estado"] == "borrador"
    assert body["institucion_id"] == str(institucion_test.id)
    assert body["ubicacion"]["coordenadas"] == {"lat": -12.05, "lng": -77.03}


async def test_crear_evento_falla_si_institucion_no_aprobada(client, auth_headers):
    admin = await User(
        nombres="Admin",
        apellidos="Pendiente",
        correo="admin-pendiente@otra.edu.pe",
        password_hash="x",
        tipo_usuario=TipoUsuario.UNIVERSITARIO,
        rol=Rol.ADMIN_INSTITUCION,
        correo_verificado=True,
    ).insert()
    institucion = await Institution(
        nombre="Institución Pendiente",
        tipo_institucion=TipoInstitucion.UNIVERSIDAD,
        identificador_legal="X",
        ciudad="Lima",
        pais="Perú",
        dominios_correo=["otra.edu.pe"],
        admin_contacto_id=admin.id,
        estado_aprobacion=EstadoAprobacion.PENDIENTE,
    ).insert()
    admin.institucion_id = institucion.id
    await admin.save()

    response = await client.post(
        "/api/v1/events", json=_event_payload(), headers=auth_headers(admin)
    )

    assert response.status_code == 403
    assert response.json()["code"] == "INSTITUTION_NOT_APPROVED"


async def test_publicar_editar_y_cancelar_evento(
    client, admin_institucion_test, institucion_test, auth_headers
):
    headers = auth_headers(admin_institucion_test)
    create = await client.post("/api/v1/events", json=_event_payload(), headers=headers)
    event_id = create.json()["id"]

    publish = await client.patch(f"/api/v1/events/{event_id}/publish", headers=headers)
    assert publish.status_code == 200
    assert publish.json()["estado"] == "publicado"

    edit = await client.patch(
        f"/api/v1/events/{event_id}", json={"titulo": "Hackathon UniEventos 2026"}, headers=headers
    )
    assert edit.status_code == 200
    assert edit.json()["titulo"] == "Hackathon UniEventos 2026"

    cancel = await client.patch(
        f"/api/v1/events/{event_id}/cancel",
        json={"motivo": "Problemas de local."},
        headers=headers,
    )
    assert cancel.status_code == 200
    body = cancel.json()
    assert body["estado"] == "cancelado"
    assert body["motivo_cancelacion"] == "Problemas de local."


async def test_duplicar_evento(client, admin_institucion_test, institucion_test, auth_headers):
    headers = auth_headers(admin_institucion_test)
    create = await client.post("/api/v1/events", json=_event_payload(), headers=headers)
    event_id = create.json()["id"]

    duplicate = await client.post(f"/api/v1/events/{event_id}/duplicate", headers=headers)
    assert duplicate.status_code == 201
    body = duplicate.json()
    assert body["id"] != event_id
    assert body["estado"] == "borrador"
    assert "(copia)" in body["titulo"]


async def test_listado_respeta_visibilidad_privada(
    client, admin_institucion_test, institucion_test, estudiante_test, auth_headers
):
    headers = auth_headers(admin_institucion_test)
    create = await client.post(
        "/api/v1/events", json=_event_payload(visibilidad="privado"), headers=headers
    )
    event_id = create.json()["id"]
    await client.patch(f"/api/v1/events/{event_id}/publish", headers=headers)

    # El estudiante de la MISMA institución sí lo ve.
    same_inst = await client.get("/api/v1/events", headers=auth_headers(estudiante_test))
    assert any(e["id"] == event_id for e in same_inst.json())

    # Un usuario público (sin institución) no lo ve.
    publico = await User(
        nombres="Publico",
        apellidos="Test",
        correo="publico-eventos@gmail.com",
        password_hash="x",
        tipo_usuario=TipoUsuario.PUBLICO,
        rol=Rol.ESTUDIANTE,
        correo_verificado=True,
    ).insert()
    other = await client.get("/api/v1/events", headers=auth_headers(publico))
    assert not any(e["id"] == event_id for e in other.json())


async def test_agenda_institucional_incluye_borradores(
    client, admin_institucion_test, institucion_test, auth_headers
):
    headers = auth_headers(admin_institucion_test)
    await client.post("/api/v1/events", json=_event_payload(), headers=headers)

    agenda = await client.get("/api/v1/events/mine/agenda", headers=headers)
    assert agenda.status_code == 200
    assert len(agenda.json()) == 1
    assert agenda.json()[0]["estado"] == "borrador"


async def test_cancelar_evento_cancela_inscripciones_activas(
    client, admin_institucion_test, institucion_test, estudiante_test, auth_headers
):
    headers = auth_headers(admin_institucion_test)
    create = await client.post("/api/v1/events", json=_event_payload(), headers=headers)
    event_id = create.json()["id"]
    await client.patch(f"/api/v1/events/{event_id}/publish", headers=headers)

    register = await client.post(
        f"/api/v1/events/{event_id}/register", json={}, headers=auth_headers(estudiante_test)
    )
    assert register.status_code == 201
    assert register.json()["estado_inscripcion"] == "confirmado"

    await client.patch(
        f"/api/v1/events/{event_id}/cancel", json={"motivo": "Cancelado."}, headers=headers
    )

    event = await Event.get(event_id)
    assert event.estado == EstadoEvento.CANCELADO
    assert event.inscritos_actuales == 0

    my_regs = await client.get("/api/v1/registrations/me", headers=auth_headers(estudiante_test))
    assert my_regs.json()[0]["estado_inscripcion"] == "cancelado"
