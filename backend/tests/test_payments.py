from datetime import timedelta

from app.core.time import utcnow
from app.models.enums import CategoriaEvento, EstadoEvento, Modalidad, Visibilidad
from app.models.event import Event


async def _make_paid_event(institucion_test, admin_institucion_test) -> Event:
    return await Event(
        institucion_id=institucion_test.id,
        creado_por=admin_institucion_test.id,
        titulo="Conferencia pagada",
        descripcion="Descripción.",
        categoria=CategoriaEvento.CONFERENCIA,
        modalidad=Modalidad.VIRTUAL,
        fecha_hora_inicio=utcnow() + timedelta(days=3),
        fecha_hora_fin=utcnow() + timedelta(days=3, hours=2),
        visibilidad=Visibilidad.PUBLICO,
        estado=EstadoEvento.PUBLICADO,
        es_pagado=True,
        precio_simulado=49.9,
        moneda="PEN",
    ).insert()


async def test_flujo_checkout_simulado_completo(
    client, institucion_test, admin_institucion_test, estudiante_test, auth_headers
):
    event = await _make_paid_event(institucion_test, admin_institucion_test)
    headers = auth_headers(estudiante_test)

    register = await client.post(f"/api/v1/events/{event.id}/register", json={}, headers=headers)
    assert register.status_code == 201
    body = register.json()
    assert body["estado_inscripcion"] == "confirmado"
    assert body["requiere_pago"] is True
    assert body["pago_id"] is None

    pay = await client.post(f"/api/v1/registrations/{body['id']}/simulate-payment", headers=headers)
    assert pay.status_code == 200
    paid_body = pay.json()
    assert paid_body["requiere_pago"] is False
    assert paid_body["pago_id"] is not None


async def test_pagar_dos_veces_falla(
    client, institucion_test, admin_institucion_test, estudiante_test, auth_headers
):
    event = await _make_paid_event(institucion_test, admin_institucion_test)
    headers = auth_headers(estudiante_test)

    register = await client.post(f"/api/v1/events/{event.id}/register", json={}, headers=headers)
    reg_id = register.json()["id"]

    first = await client.post(f"/api/v1/registrations/{reg_id}/simulate-payment", headers=headers)
    assert first.status_code == 200

    second = await client.post(f"/api/v1/registrations/{reg_id}/simulate-payment", headers=headers)
    assert second.status_code == 409
    assert second.json()["code"] == "ALREADY_PAID"


async def test_pagar_inscripcion_que_no_requiere_pago_falla(
    client, institucion_test, admin_institucion_test, estudiante_test, auth_headers
):
    event = await Event(
        institucion_id=institucion_test.id,
        creado_por=admin_institucion_test.id,
        titulo="Evento gratis",
        descripcion="Descripción.",
        categoria=CategoriaEvento.TALLER,
        modalidad=Modalidad.VIRTUAL,
        fecha_hora_inicio=utcnow() + timedelta(days=3),
        fecha_hora_fin=utcnow() + timedelta(days=3, hours=1),
        visibilidad=Visibilidad.PUBLICO,
        estado=EstadoEvento.PUBLICADO,
        es_pagado=False,
    ).insert()
    headers = auth_headers(estudiante_test)

    register = await client.post(f"/api/v1/events/{event.id}/register", json={}, headers=headers)
    reg_id = register.json()["id"]

    pay = await client.post(f"/api/v1/registrations/{reg_id}/simulate-payment", headers=headers)
    assert pay.status_code == 409
    assert pay.json()["code"] == "PAYMENT_NOT_REQUIRED"
