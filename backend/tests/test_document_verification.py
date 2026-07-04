from app.models.enums import DocumentoVerificado
from app.models.user import User


async def _upload(client, headers, texto: str, tipo_documento: str = "carnet_universitario"):
    return await client.post(
        "/api/v1/users/me/document-verification",
        data={"tipo_documento": tipo_documento},
        files={"imagen": ("documento.txt", texto.encode("utf-8"), "text/plain")},
        headers=headers,
    )


async def test_verificacion_aprobada_automaticamente(client, estudiante_test, auth_headers):
    nombre_completo = f"{estudiante_test.nombres} {estudiante_test.apellidos}"
    response = await _upload(client, auth_headers(estudiante_test), nombre_completo)

    assert response.status_code == 200
    body = response.json()
    assert body["resultado"] == "aprobado_automatico"
    assert body["porcentaje_similitud"] == 100.0

    user = await User.get(estudiante_test.id)
    assert user.documento_verificado == DocumentoVerificado.VERIFICADO


async def test_verificacion_queda_pendiente_de_revision(client, estudiante_test, auth_headers):
    headers = auth_headers(estudiante_test)
    response = await _upload(client, headers, "un nombre completamente distinto")

    assert response.status_code == 200
    body = response.json()
    assert body["resultado"] == "pendiente_revision"

    user = await User.get(estudiante_test.id)
    assert user.documento_verificado == DocumentoVerificado.PENDIENTE


async def test_status_refleja_ultimo_intento(client, estudiante_test, auth_headers):
    await _upload(client, auth_headers(estudiante_test), "nombre distinto")

    response = await client.get(
        "/api/v1/users/me/document-verification/status", headers=auth_headers(estudiante_test)
    )

    assert response.status_code == 200
    body = response.json()
    assert body["documento_verificado"] == "pendiente"
    assert body["ultimo_intento"]["resultado"] == "pendiente_revision"


async def test_cola_de_revision_y_aprobacion_manual(
    client, admin_institucion_test, estudiante_test, auth_headers
):
    await _upload(client, auth_headers(estudiante_test), "nombre que no matchea")

    pending = await client.get(
        "/api/v1/verification/pending", headers=auth_headers(admin_institucion_test)
    )
    assert pending.status_code == 200
    items = pending.json()
    assert len(items) == 1
    verification_id = items[0]["id"]
    assert items[0]["usuario_correo"] == estudiante_test.correo

    approve = await client.patch(
        f"/api/v1/verification/{verification_id}/approve",
        headers=auth_headers(admin_institucion_test),
    )
    assert approve.status_code == 200
    assert approve.json()["resultado"] == "aprobado_manual"

    user = await User.get(estudiante_test.id)
    assert user.documento_verificado == DocumentoVerificado.VERIFICADO


async def test_rechazo_manual_con_comentario(
    client, admin_institucion_test, estudiante_test, auth_headers
):
    await _upload(client, auth_headers(estudiante_test), "nombre que no matchea")

    pending = await client.get(
        "/api/v1/verification/pending", headers=auth_headers(admin_institucion_test)
    )
    verification_id = pending.json()[0]["id"]

    reject = await client.patch(
        f"/api/v1/verification/{verification_id}/reject",
        json={"comentario": "La foto no es legible."},
        headers=auth_headers(admin_institucion_test),
    )
    assert reject.status_code == 200
    body = reject.json()
    assert body["resultado"] == "rechazado_manual"
    assert body["comentario_revision"] == "La foto no es legible."

    user = await User.get(estudiante_test.id)
    assert user.documento_verificado == DocumentoVerificado.RECHAZADO
