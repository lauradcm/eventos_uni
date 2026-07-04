from datetime import timedelta

from app.core.time import utcnow
from app.models.enums import (
    CategoriaEvento,
    EstadoAprobacion,
    EstadoAsistencia,
    EstadoEvento,
    EstadoInscripcion,
    Modalidad,
    Rol,
    TipoInstitucion,
    TipoUsuario,
    Visibilidad,
)
from app.models.event import Event
from app.models.institution import Institution
from app.models.registration import Registration
from app.models.user import User


async def _make_event_with_registrations(institucion_test, admin_institucion_test) -> Event:
    event = await Event(
        institucion_id=institucion_test.id,
        creado_por=admin_institucion_test.id,
        titulo="Evento con reporte",
        descripcion="Descripción.",
        categoria=CategoriaEvento.CONFERENCIA,
        modalidad=Modalidad.VIRTUAL,
        fecha_hora_inicio=utcnow() - timedelta(days=1),
        fecha_hora_fin=utcnow() - timedelta(hours=22),
        visibilidad=Visibilidad.PUBLICO,
        estado=EstadoEvento.FINALIZADO,
        calificacion_promedio=4.5,
        total_resenas=2,
    ).insert()

    asistio = await User(
        nombres="Ana",
        apellidos="Asistio",
        correo="ana.asistio@test.edu.pe",
        password_hash="x",
        tipo_usuario=TipoUsuario.UNIVERSITARIO,
        rol=Rol.ESTUDIANTE,
        institucion_id=institucion_test.id,
        correo_verificado=True,
    ).insert()
    no_asistio = await User(
        nombres="Beto",
        apellidos="NoAsistio",
        correo="beto.noasistio@test.edu.pe",
        password_hash="x",
        tipo_usuario=TipoUsuario.UNIVERSITARIO,
        rol=Rol.ESTUDIANTE,
        institucion_id=institucion_test.id,
        correo_verificado=True,
    ).insert()

    await Registration(
        usuario_id=asistio.id,
        evento_id=event.id,
        estado_inscripcion=EstadoInscripcion.CONFIRMADO,
        estado_asistencia=EstadoAsistencia.ASISTIO,
        activa=True,
    ).insert()
    await Registration(
        usuario_id=no_asistio.id,
        evento_id=event.id,
        estado_inscripcion=EstadoInscripcion.CONFIRMADO,
        estado_asistencia=EstadoAsistencia.NO_ASISTIO,
        activa=True,
    ).insert()

    return event


async def test_reporte_de_evento_calcula_show_up_rate(
    client, institucion_test, admin_institucion_test, auth_headers
):
    event = await _make_event_with_registrations(institucion_test, admin_institucion_test)
    headers = auth_headers(admin_institucion_test)

    response = await client.get(f"/api/v1/events/{event.id}/report", headers=headers)
    assert response.status_code == 200
    body = response.json()
    assert body["confirmados"] == 2
    assert body["asistieron"] == 1
    assert body["no_asistieron"] == 1
    assert body["show_up_rate"] == 0.5
    assert body["calificacion_promedio"] == 4.5
    assert body["total_resenas"] == 2


async def test_reporte_de_evento_de_otra_institucion_falla(
    client, institucion_test, admin_institucion_test, auth_headers
):
    event = await _make_event_with_registrations(institucion_test, admin_institucion_test)

    otra_institucion_admin = await User(
        nombres="Otro",
        apellidos="Admin",
        correo="otro-admin@otra.edu.pe",
        password_hash="x",
        tipo_usuario=TipoUsuario.UNIVERSITARIO,
        rol=Rol.ADMIN_INSTITUCION,
        correo_verificado=True,
    ).insert()
    otra_institucion = await Institution(
        nombre="Otra Universidad",
        tipo_institucion=TipoInstitucion.UNIVERSIDAD,
        identificador_legal="OTRA-000",
        ciudad="Lima",
        pais="Perú",
        dominios_correo=["otra.edu.pe"],
        admin_contacto_id=otra_institucion_admin.id,
        estado_aprobacion=EstadoAprobacion.APROBADO,
    ).insert()
    otra_institucion_admin.institucion_id = otra_institucion.id
    await otra_institucion_admin.save()

    headers = auth_headers(otra_institucion_admin)
    response = await client.get(f"/api/v1/events/{event.id}/report", headers=headers)
    assert response.status_code == 403


async def test_metricas_globales_requiere_super_admin(
    client, institucion_test, admin_institucion_test, super_admin_test, auth_headers
):
    forbidden = await client.get(
        "/api/v1/platform/metrics", headers=auth_headers(admin_institucion_test)
    )
    assert forbidden.status_code == 403

    ok = await client.get("/api/v1/platform/metrics", headers=auth_headers(super_admin_test))
    assert ok.status_code == 200
    body = ok.json()
    assert body["instituciones_activas"] >= 1
    assert "eventos_totales" in body
    assert "usuarios_activos" in body
