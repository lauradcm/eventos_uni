"""Lógica de negocio de inscripciones — ver product.md CU-07, CU-08, CU-09,
sección 7 reglas #4 y #5.

**La transacción es el corazón de este módulo.** El chequeo de cupo y el
incremento de `inscritos_actuales` usan operaciones atómicas de Mongo
directamente sobre las colecciones (`get_motor_collection()`), no a través de
Beanie, para que no haya ambigüedad sobre qué corre dentro de la sesión:

1. `find_one_and_update` con filtro `{"_id": evento, "inscritos_actuales":
   {"$lt": cupo_maximo}}` — esto YA es atómico a nivel de un solo documento
   sin necesitar transacción (Mongo serializa escrituras sobre el mismo
   documento); si dos requests concurrentes compiten por el último cupo,
   solo una consigue un resultado no nulo del `find_one_and_update`.
2. Se envuelve además en una transacción multi-documento (`events` +
   `registrations`) para que el incremento del contador y la creación del
   documento de inscripción sean una sola unidad atómica — si el insert
   fallara, el incremento se revierte solo.
3. Se usa `session.with_transaction(callback)` (no `start_transaction()` a
   mano) porque Mongo puede abortar una transacción con
   `TransientTransactionError`/`WriteConflict` cuando dos transacciones
   concurrentes tocan el mismo documento (`events._id`) — exactamente lo que
   pasa cuando muchos usuarios se inscriben al mismo evento a la vez.
   `with_transaction` reintenta automáticamente esos casos; sin reintento, el
   test de concurrencia sería intermitente.

Decisiones no explícitas en las specs:
- Regla #4 se valida ANTES de la transacción (gate de solo-lectura, no
  necesita atomicidad) y rechaza con un error claro
  (`DOCUMENT_VERIFICATION_REQUIRED`) — nunca convierte silenciosamente en
  lista de espera, tal como pidió el usuario explícitamente.
- `requiere_pago` se copia de `evento.es_pagado` sin importar si la
  inscripción queda `confirmado` o `en_espera` (paga cuando le corresponda,
  esté donde esté en la cola).
- Promoción de lista de espera solo ocurre al cancelar una inscripción que
  estaba `confirmado` (ocupaba un cupo real); cancelar una que estaba
  `en_espera` solo libera su propio lugar en la cola, no dispara promoción.
- "Notifica" (al promovido, al inscribirse, etc.) no se implementa —
  Notificaciones es Fase 9, no existe todavía.
"""

from pymongo.errors import DuplicateKeyError

from app.core.exceptions import ConflictError, ForbiddenError, NotFoundError
from app.core.time import utcnow
from app.models.enums import (
    DocumentoVerificado,
    EstadoAsistencia,
    EstadoEvento,
    EstadoInscripcion,
    ReferenciaTipo,
    TipoNotificacion,
    Visibilidad,
)
from app.models.event import Event
from app.models.registration import Registration
from app.models.user import User
from app.schemas.registration import CreateRegistrationRequest, RegistrationPublic
from app.services import notification_service


async def _get_event_or_404(event_id: str) -> Event:
    event = await Event.get(event_id)
    if event is None:
        raise NotFoundError("Evento no encontrado.")
    return event


async def register_to_event(
    current_user: User, event_id: str, data: CreateRegistrationRequest
) -> RegistrationPublic:
    event = await _get_event_or_404(event_id)

    if event.estado != EstadoEvento.PUBLICADO:
        raise ConflictError("Solo puedes inscribirte a eventos publicados.")

    is_owner_institution = event.institucion_id == current_user.institucion_id
    if event.visibilidad == Visibilidad.PRIVADO and not is_owner_institution:
        raise ForbiddenError("Este evento es privado para otra institución.")

    if event.requiere_verificacion_documento and current_user.documento_verificado != (
        DocumentoVerificado.VERIFICADO
    ):
        raise ForbiddenError(
            "Este evento requiere que tu documento de identidad esté verificado "
            "para poder inscribirte.",
            code="DOCUMENT_VERIFICATION_REQUIRED",
        )

    existing = await Registration.find_one(
        Registration.usuario_id == current_user.id,
        Registration.evento_id == event.id,
        Registration.activa == True,  # noqa: E712
    )
    if existing is not None:
        raise ConflictError(
            "Ya tienes una inscripción activa para este evento.", code="ALREADY_REGISTERED"
        )

    events_col = Event.get_motor_collection()
    registrations_col = Registration.get_motor_collection()
    # La sesión de la transacción DEBE venir del mismo MongoClient al que
    # están ligadas estas colecciones (el que usó `init_beanie`) — no del
    # cliente global de `app.db.client`, que en tests es un cliente distinto
    # apuntando a la base de datos `_test` (Mongo lo rechaza si no coinciden:
    # "Can only use session with the MongoClient that started it").
    client = events_col.database.client
    outcome: dict = {}

    async def _txn(session):
        if event.cupo_maximo is None:
            await events_col.update_one(
                {"_id": event.id}, {"$inc": {"inscritos_actuales": 1}}, session=session
            )
            confirmado = True
        else:
            claimed = await events_col.find_one_and_update(
                {"_id": event.id, "inscritos_actuales": {"$lt": event.cupo_maximo}},
                {"$inc": {"inscritos_actuales": 1}},
                session=session,
            )
            confirmado = claimed is not None
            if not confirmado:
                await events_col.update_one(
                    {"_id": event.id}, {"$inc": {"en_espera_actual": 1}}, session=session
                )

        estado = EstadoInscripcion.CONFIRMADO if confirmado else EstadoInscripcion.EN_ESPERA
        now = utcnow()
        doc = {
            "usuario_id": current_user.id,
            "evento_id": event.id,
            "estado_inscripcion": estado.value,
            "estado_asistencia": EstadoAsistencia.PENDIENTE.value,
            "metodo_validacion": None,
            "validado_por": None,
            "fecha_checkin": None,
            "respuestas_formulario": [r.model_dump() for r in data.respuestas_formulario],
            "requiere_pago": event.es_pagado,
            "pago_id": None,
            "fecha_registro": now,
            "fecha_cancelacion": None,
            "activa": True,
            "created_at": now,
            "updated_at": now,
        }
        insert_result = await registrations_col.insert_one(doc, session=session)
        outcome["id"] = insert_result.inserted_id

    async with await client.start_session() as session:
        try:
            await session.with_transaction(_txn)
        except DuplicateKeyError as exc:
            raise ConflictError(
                "Ya tienes una inscripción activa para este evento.", code="ALREADY_REGISTERED"
            ) from exc

    registration = await Registration.get(outcome["id"])
    return RegistrationPublic.from_registration(registration)


async def cancel_registration(current_user: User, registration_id: str) -> RegistrationPublic:
    registration = await Registration.get(registration_id)
    if registration is None:
        raise NotFoundError("Inscripción no encontrada.")
    if registration.usuario_id != current_user.id:
        raise ForbiddenError("No puedes cancelar la inscripción de otro usuario.")
    if not registration.activa:
        raise ConflictError("Esta inscripción ya está cancelada.")

    events_col = Event.get_motor_collection()
    registrations_col = Registration.get_motor_collection()
    client = events_col.database.client
    was_confirmado = registration.estado_inscripcion == EstadoInscripcion.CONFIRMADO
    outcome: dict = {}

    async def _txn(session):
        now = utcnow()
        await registrations_col.update_one(
            {"_id": registration.id},
            {
                "$set": {
                    "estado_inscripcion": "cancelado",
                    "activa": False,
                    "fecha_cancelacion": now,
                    "updated_at": now,
                }
            },
            session=session,
        )

        if was_confirmado:
            await events_col.update_one(
                {"_id": registration.evento_id},
                {"$inc": {"inscritos_actuales": -1}},
                session=session,
            )
            promoted = await registrations_col.find_one_and_update(
                {
                    "evento_id": registration.evento_id,
                    "estado_inscripcion": "en_espera",
                    "activa": True,
                },
                {"$set": {"estado_inscripcion": "confirmado", "updated_at": now}},
                sort=[("fecha_registro", 1)],
                session=session,
            )
            if promoted is not None:
                await events_col.update_one(
                    {"_id": registration.evento_id},
                    {"$inc": {"inscritos_actuales": 1, "en_espera_actual": -1}},
                    session=session,
                )
                outcome["promoted_usuario_id"] = promoted["usuario_id"]
        else:
            await events_col.update_one(
                {"_id": registration.evento_id},
                {"$inc": {"en_espera_actual": -1}},
                session=session,
            )

    async with await client.start_session() as session:
        await session.with_transaction(_txn)

    # Regla #11: notifica FUERA de la transacción (ya confirmada) a quien
    # fue promovido desde la lista de espera.
    if "promoted_usuario_id" in outcome:
        event = await Event.get(registration.evento_id)
        await notification_service.create_and_send(
            outcome["promoted_usuario_id"],
            TipoNotificacion.PROMOCION_LISTA_ESPERA,
            "Pasaste de lista de espera a confirmado",
            f"Se liberó un cupo en '{event.titulo}' y quedaste confirmado.",
            referencia_tipo=ReferenciaTipo.EVENTO,
            referencia_id=registration.evento_id,
        )

    updated = await Registration.get(registration.id)
    return RegistrationPublic.from_registration(updated)


async def list_my_registrations(current_user: User) -> list[RegistrationPublic]:
    registrations = (
        await Registration.find(Registration.usuario_id == current_user.id)
        .sort(-Registration.fecha_registro)
        .to_list()
    )
    return [RegistrationPublic.from_registration(r) for r in registrations]
