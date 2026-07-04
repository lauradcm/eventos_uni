from app.models.enums import EstadoResena
from app.models.review import Review
from app.models.user import User


async def _make_review(estudiante_test, evento_test) -> Review:
    from app.models.enums import EstadoAsistencia, EstadoInscripcion
    from app.models.registration import Registration

    registration = await Registration(
        usuario_id=estudiante_test.id,
        evento_id=evento_test.id,
        estado_inscripcion=EstadoInscripcion.CONFIRMADO,
        estado_asistencia=EstadoAsistencia.ASISTIO,
        activa=True,
    ).insert()
    return await Review(
        usuario_id=estudiante_test.id,
        evento_id=evento_test.id,
        registration_id=registration.id,
        calificacion=1,
        comentario="Contenido ofensivo",
        estado=EstadoResena.ACTIVO,
    ).insert()


async def test_reportar_resena_y_resolver_como_valido_la_oculta(
    client, institucion_test, estudiante_test, evento_test, super_admin_test, auth_headers
):
    review = await _make_review(estudiante_test, evento_test)
    reporter_headers = auth_headers(estudiante_test)

    create = await client.post(
        "/api/v1/abuse-reports",
        json={
            "tipo_entidad_reportada": "resena",
            "entidad_id": str(review.id),
            "motivo": "Lenguaje ofensivo",
        },
        headers=reporter_headers,
    )
    assert create.status_code == 201
    report_id = create.json()["id"]

    admin_headers = auth_headers(super_admin_test)
    pending = await client.get("/api/v1/abuse-reports", headers=admin_headers)
    assert pending.status_code == 200
    assert any(r["id"] == report_id for r in pending.json())

    resolve = await client.patch(
        f"/api/v1/abuse-reports/{report_id}/resolve",
        json={"valido": True},
        headers=admin_headers,
    )
    assert resolve.status_code == 200
    assert resolve.json()["estado"] == "revisado_valido"

    updated_review = await Review.get(review.id)
    assert updated_review.estado == EstadoResena.OCULTO_POR_MODERACION


async def test_reportar_usuario_y_resolver_como_valido_lo_suspende(
    client, institucion_test, estudiante_test, super_admin_test, auth_headers
):
    create = await client.post(
        "/api/v1/abuse-reports",
        json={
            "tipo_entidad_reportada": "usuario",
            "entidad_id": str(estudiante_test.id),
            "motivo": "Comportamiento abusivo reiterado",
        },
        headers=auth_headers(estudiante_test),
    )
    assert create.status_code == 201
    report_id = create.json()["id"]

    resolve = await client.patch(
        f"/api/v1/abuse-reports/{report_id}/resolve",
        json={"valido": True},
        headers=auth_headers(super_admin_test),
    )
    assert resolve.status_code == 200

    updated_user = await User.get(estudiante_test.id)
    assert updated_user.estado_cuenta == "suspendido"


async def test_resolver_como_invalido_no_aplica_ninguna_accion(
    client, institucion_test, estudiante_test, super_admin_test, auth_headers
):
    create = await client.post(
        "/api/v1/abuse-reports",
        json={
            "tipo_entidad_reportada": "usuario",
            "entidad_id": str(estudiante_test.id),
            "motivo": "Reporte sin fundamento",
        },
        headers=auth_headers(estudiante_test),
    )
    report_id = create.json()["id"]

    resolve = await client.patch(
        f"/api/v1/abuse-reports/{report_id}/resolve",
        json={"valido": False},
        headers=auth_headers(super_admin_test),
    )
    assert resolve.status_code == 200
    assert resolve.json()["estado"] == "revisado_invalido"

    updated_user = await User.get(estudiante_test.id)
    assert updated_user.estado_cuenta == "activo"


async def test_no_super_admin_no_puede_listar_ni_resolver_reportes(
    client, institucion_test, estudiante_test, admin_institucion_test, auth_headers
):
    create = await client.post(
        "/api/v1/abuse-reports",
        json={
            "tipo_entidad_reportada": "usuario",
            "entidad_id": str(estudiante_test.id),
            "motivo": "motivo",
        },
        headers=auth_headers(estudiante_test),
    )
    report_id = create.json()["id"]

    admin_headers = auth_headers(admin_institucion_test)
    list_response = await client.get("/api/v1/abuse-reports", headers=admin_headers)
    assert list_response.status_code == 403

    resolve_response = await client.patch(
        f"/api/v1/abuse-reports/{report_id}/resolve",
        json={"valido": True},
        headers=admin_headers,
    )
    assert resolve_response.status_code == 403
