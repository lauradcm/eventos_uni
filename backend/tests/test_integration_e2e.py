"""Test de integración end-to-end completo — Fase 12, pedido explícito del
usuario: registro -> verificación de correo -> verificación de documento ->
inscripción con cupo límite (incluyendo concurrencia) -> código de
asistencia -> reseña -> notificación generada en el camino.

Corre contra la base de datos de test dedicada (`<db>_test` en el mismo
cluster de Atlas configurado en `.env`, ver `conftest.py::_test_db`) —
la misma que usa el resto de la suite, NO Atlas de desarrollo/seed. Se eligió
así (en vez de una base separada nueva) porque: (a) ya está aislada de los
datos de seed real, (b) se limpia sola al final de la sesión
(`_clean_collections`/`client.drop_database`), y (c) evita mantener DOS
configuraciones de test distintas para un solo proyecto.

El criterio de aceptación pide correrlo 3 veces para descartar flakiness —
la parte de concurrencia usa el mismo patrón (`asyncio.gather`) ya probado
en `test_registrations.py::test_concurrencia_cupo_uno_no_hay_overbooking`.
"""

import asyncio
from datetime import timedelta

from app.core.security import create_access_token, hash_password
from app.core.time import utcnow
from app.models.enums import (
    CategoriaEvento,
    EstadoEvento,
    Modalidad,
    Rol,
    TipoUsuario,
    TipoVerificationCode,
    Visibilidad,
)
from app.models.event import Event
from app.models.notification import Notification
from app.models.user import User
from app.models.verification_code import VerificationCode
from tests.conftest import TEST_DOMAIN


async def _make_event(institucion_test, admin_institucion_test, **overrides) -> Event:
    fields = dict(
        institucion_id=institucion_test.id,
        creado_por=admin_institucion_test.id,
        titulo="Evento integración E2E",
        descripcion="Descripción.",
        categoria=CategoriaEvento.CONFERENCIA,
        modalidad=Modalidad.VIRTUAL,
        fecha_hora_inicio=utcnow() + timedelta(days=1),
        fecha_hora_fin=utcnow() + timedelta(days=1, hours=2),
        cupo_maximo=2,
        visibilidad=Visibilidad.PUBLICO,
        estado=EstadoEvento.PUBLICADO,
    )
    fields.update(overrides)
    return await Event(**fields).insert()


async def test_flujo_completo_registro_hasta_resena(
    client, institucion_test, admin_institucion_test
):
    correo = "protagonista.e2e@" + TEST_DOMAIN

    # 1. Registro (universitario, dominio de institución aprobada).
    register = await client.post(
        "/api/v1/auth/register",
        json={
            "nombres": "Proto",
            "apellidos": "Gonista",
            "correo": correo,
            "password": "password123",
        },
    )
    assert register.status_code == 201
    assert register.json()["requiere_verificacion_correo"] is True

    # 2. Verificación de correo (OTP real generado por el flujo, no mockeado).
    otp = await VerificationCode.find_one(
        VerificationCode.correo == correo,
        VerificationCode.tipo == TipoVerificationCode.VERIFICACION_CORREO,
    )
    assert otp is not None
    verify = await client.post(
        "/api/v1/auth/verify-email", json={"correo": correo, "codigo": otp.codigo}
    )
    assert verify.status_code == 200

    login = await client.post(
        "/api/v1/auth/login", json={"correo": correo, "password": "password123"}
    )
    assert login.status_code == 200
    token = login.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    # 3. Verificación de documento (mock OCR: texto plano == nombre -> aprobado_automatico).
    doc = await client.post(
        "/api/v1/users/me/document-verification",
        data={"tipo_documento": "carnet_universitario"},
        files={"imagen": ("carnet.txt", b"Proto Gonista", "text/plain")},
        headers=headers,
    )
    assert doc.status_code == 200
    assert doc.json()["resultado"] == "aprobado_automatico"

    # 4. Inscripción con cupo (el protagonista tiene cupo de sobra, confirmado directo).
    event = await _make_event(institucion_test, admin_institucion_test, cupo_maximo=2)
    register_event = await client.post(
        f"/api/v1/events/{event.id}/register", json={}, headers=headers
    )
    assert register_event.status_code == 201
    registration_body = register_event.json()
    assert registration_body["estado_inscripcion"] == "confirmado"

    # 4b. Concurrencia obligatoria: evento aparte con cupo=1 y 8 usuarios
    #     simultáneos (asyncio.gather) -> exactamente 1 confirmado, 0 overbooking.
    cupo_event = await _make_event(
        institucion_test, admin_institucion_test, titulo="Evento cupo=1 E2E", cupo_maximo=1
    )
    concurrent_users = [
        await User(
            nombres=f"Concurrente{i}",
            apellidos="Test",
            correo=f"concurrente-e2e-{i}@{TEST_DOMAIN}",
            password_hash=hash_password("password123"),
            tipo_usuario=TipoUsuario.UNIVERSITARIO,
            rol=Rol.ESTUDIANTE,
            institucion_id=institucion_test.id,
            correo_verificado=True,
        ).insert()
        for i in range(8)
    ]

    async def _register_concurrent(user: User):
        token = create_access_token(str(user.id))
        return await client.post(
            f"/api/v1/events/{cupo_event.id}/register",
            json={},
            headers={"Authorization": f"Bearer {token}"},
        )

    responses = await asyncio.gather(*[_register_concurrent(u) for u in concurrent_users])
    estados = [r.json()["estado_inscripcion"] for r in responses]
    assert estados.count("confirmado") == 1
    assert estados.count("en_espera") == 7

    # 5. Código de asistencia: activar + canjear (dispara notificación codigo_habilitado).
    activate = await client.post(
        f"/api/v1/events/{event.id}/attendance-code/activate",
        json={"duracion_minutos": 30},
        headers={"Authorization": f"Bearer {create_access_token(str(admin_institucion_test.id))}"},
    )
    assert activate.status_code == 200
    codigo = activate.json()["codigo"]

    checkin = await client.post(
        f"/api/v1/registrations/{registration_body['id']}/check-in-code",
        json={"codigo": codigo},
        headers=headers,
    )
    assert checkin.status_code == 200
    assert checkin.json()["estado_asistencia"] == "asistio"

    # 6. Reseña (solo posible porque estado_asistencia=asistio).
    review = await client.post(
        f"/api/v1/events/{event.id}/reviews",
        json={"calificacion": 5, "comentario": "Excelente."},
        headers=headers,
    )
    assert review.status_code == 201

    # 7. Notificación generada en el camino (código de asistencia habilitado).
    user = await User.find_one(User.correo == correo)
    notifications = await Notification.find(Notification.usuario_id == user.id).to_list()
    assert any(n.tipo == "codigo_habilitado" for n in notifications)
