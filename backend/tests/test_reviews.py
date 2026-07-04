from datetime import timedelta

from app.core.time import utcnow
from app.models.enums import EstadoAsistencia, EstadoInscripcion
from app.models.event import Event
from app.models.registration import Registration
from app.models.review import Review
from app.models.user import User
from tests.conftest import TEST_DOMAIN


async def _make_attended_registration(evento: Event, usuario: User) -> Registration:
    return await Registration(
        usuario_id=usuario.id,
        evento_id=evento.id,
        estado_inscripcion=EstadoInscripcion.CONFIRMADO,
        estado_asistencia=EstadoAsistencia.ASISTIO,
    ).insert()


async def test_crear_resena_habiendo_asistido(client, evento_test, estudiante_test, auth_headers):
    await _make_attended_registration(evento_test, estudiante_test)

    response = await client.post(
        f"/api/v1/events/{evento_test.id}/reviews",
        json={"calificacion": 5, "comentario": "Excelente evento."},
        headers=auth_headers(estudiante_test),
    )

    assert response.status_code == 201
    body = response.json()
    assert body["calificacion"] == 5
    assert body["comentario"] == "Excelente evento."

    event = await Event.get(evento_test.id)
    assert event.calificacion_promedio == 5.0
    assert event.total_resenas == 1


async def test_crear_resena_sin_haber_asistido_falla(
    client, evento_test, estudiante_test, auth_headers
):
    # Inscripción existe pero estado_asistencia sigue en `pendiente` (default).
    await Registration(
        usuario_id=estudiante_test.id,
        evento_id=evento_test.id,
        estado_inscripcion=EstadoInscripcion.CONFIRMADO,
    ).insert()

    response = await client.post(
        f"/api/v1/events/{evento_test.id}/reviews",
        json={"calificacion": 4},
        headers=auth_headers(estudiante_test),
    )

    assert response.status_code == 403
    assert response.json()["code"] == "ATTENDANCE_REQUIRED"


async def test_doble_resena_falla(client, evento_test, estudiante_test, auth_headers):
    await _make_attended_registration(evento_test, estudiante_test)
    headers = auth_headers(estudiante_test)

    first = await client.post(
        f"/api/v1/events/{evento_test.id}/reviews", json={"calificacion": 4}, headers=headers
    )
    assert first.status_code == 201

    second = await client.post(
        f"/api/v1/events/{evento_test.id}/reviews", json={"calificacion": 3}, headers=headers
    )
    assert second.status_code == 409
    assert second.json()["code"] == "ALREADY_REVIEWED"


async def test_recalculo_promedio_con_varias_resenas(client, evento_test, institucion_test):
    calificaciones = [5, 3, 4]
    for i, calificacion in enumerate(calificaciones):
        usuario = await User(
            nombres=f"Usuario{i}",
            apellidos="Test",
            correo=f"resena-{i}@{TEST_DOMAIN}",
            password_hash="x",
            tipo_usuario="universitario",
            rol="estudiante",
            institucion_id=institucion_test.id,
            correo_verificado=True,
        ).insert()
        await _make_attended_registration(evento_test, usuario)
        await Review(
            usuario_id=usuario.id,
            evento_id=evento_test.id,
            registration_id=usuario.id,  # no importa para este test directo a la colección
            calificacion=calificacion,
        ).insert()

    # Fuerza el recalculo llamando al service directamente (sin pasar por
    # create_review, ya insertamos las reviews directo a la colección arriba).
    from app.services.review_service import _recalculate_event_rating

    await _recalculate_event_rating(evento_test.id)

    event = await Event.get(evento_test.id)
    assert event.total_resenas == 3
    assert event.calificacion_promedio == round(sum(calificaciones) / 3, 2)


async def test_editar_resena_dentro_de_ventana(client, evento_test, estudiante_test, auth_headers):
    await _make_attended_registration(evento_test, estudiante_test)
    headers = auth_headers(estudiante_test)

    create = await client.post(
        f"/api/v1/events/{evento_test.id}/reviews", json={"calificacion": 2}, headers=headers
    )
    review_id = create.json()["id"]

    update = await client.patch(
        f"/api/v1/reviews/{review_id}",
        json={"calificacion": 5, "comentario": "Cambié de opinión."},
        headers=headers,
    )
    assert update.status_code == 200
    assert update.json()["calificacion"] == 5

    event = await Event.get(evento_test.id)
    assert event.calificacion_promedio == 5.0


async def test_editar_resena_fuera_de_ventana_falla(
    client, evento_test, estudiante_test, auth_headers
):
    registration = await _make_attended_registration(evento_test, estudiante_test)
    review = await Review(
        usuario_id=estudiante_test.id,
        evento_id=evento_test.id,
        registration_id=registration.id,
        calificacion=3,
        created_at=utcnow() - timedelta(days=20),
    ).insert()

    response = await client.patch(
        f"/api/v1/reviews/{review.id}",
        json={"calificacion": 5},
        headers=auth_headers(estudiante_test),
    )

    assert response.status_code == 409
    assert response.json()["code"] == "EDIT_WINDOW_EXPIRED"
