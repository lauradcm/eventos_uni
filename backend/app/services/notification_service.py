"""Notificaciones — ver product.md sección 7 regla #11, CU-15, database.md
sección 10.

`create_and_send` es el punto de entrada central que deben usar TODOS los
disparadores (cambio/cancelación de evento, código habilitado, resultado de
verificación, promoción de lista de espera): inserta el documento en Mongo y,
si el usuario tiene `expo_push_token` Y `EXPO_ACCESS_TOKEN` está configurado,
intenta un push real vía Expo Push API con `httpx` (ya en requirements.txt).
Si cualquiera de esas dos condiciones falta, NO falla — solo lo deja
registrado en logs y `enviado_push` queda en `False`. Esto es a propósito:
ningún flujo principal (cancelar evento, activar código de asistencia, etc.)
debe romperse porque un push no se pudo enviar.
"""

import sys
from typing import Any

import httpx

from app.core.config import get_settings
from app.core.exceptions import ForbiddenError, NotFoundError
from app.models.enums import ReferenciaTipo, TipoNotificacion
from app.models.notification import Notification
from app.models.user import User
from app.schemas.notification import NotificationPublic, PaginatedNotifications

EXPO_PUSH_URL = "https://exp.host/--/api/v2/push/send"


async def create_and_send(
    usuario_id: Any,
    tipo: TipoNotificacion,
    titulo: str,
    mensaje: str,
    referencia_tipo: ReferenciaTipo | None = None,
    referencia_id: Any = None,
) -> Notification:
    notification = await Notification(
        usuario_id=usuario_id,
        tipo=tipo,
        titulo=titulo,
        mensaje=mensaje,
        referencia_tipo=referencia_tipo,
        referencia_id=referencia_id,
    ).insert()

    settings = get_settings()
    user = await User.get(usuario_id)
    if user is None or not user.expo_push_token or not settings.expo_access_token:
        print(
            f"[notifications] MOCK — usuario={usuario_id} tipo={tipo.value} titulo={titulo!r} "
            "(sin expo_push_token o EXPO_ACCESS_TOKEN; queda solo en Mongo, no se envía push real)",
            file=sys.stderr,
        )
        return notification

    try:
        async with httpx.AsyncClient(timeout=5.0) as client:
            response = await client.post(
                EXPO_PUSH_URL,
                json={
                    "to": user.expo_push_token,
                    "title": titulo,
                    "body": mensaje,
                    "data": {
                        "tipo": tipo.value,
                        "referencia_id": str(referencia_id) if referencia_id else None,
                    },
                },
                headers={
                    "Authorization": f"Bearer {settings.expo_access_token}",
                    "Content-Type": "application/json",
                },
            )
        if response.status_code == 200:
            notification.enviado_push = True
            await notification.save()
        else:
            print(
                f"[notifications] Expo Push API respondió {response.status_code}: {response.text}",
                file=sys.stderr,
            )
    except httpx.HTTPError as exc:
        print(f"[notifications] Error de red enviando push: {exc}", file=sys.stderr)

    return notification


async def list_my_notifications(
    current_user: User, page: int = 1, page_size: int = 20
) -> PaginatedNotifications:
    skip = (page - 1) * page_size
    query = Notification.find(Notification.usuario_id == current_user.id).sort(
        -Notification.created_at
    )
    total = await query.count()
    items = await query.skip(skip).limit(page_size).to_list()
    unread_count = await Notification.find(
        Notification.usuario_id == current_user.id,
        Notification.leido == False,  # noqa: E712
    ).count()
    return PaginatedNotifications(
        items=[NotificationPublic.from_notification(n) for n in items],
        page=page,
        page_size=page_size,
        total=total,
        unread_count=unread_count,
    )


async def mark_read(current_user: User, notification_id: str) -> NotificationPublic:
    notification = await Notification.get(notification_id)
    if notification is None:
        raise NotFoundError("Notificación no encontrada.")
    if notification.usuario_id != current_user.id:
        raise ForbiddenError("No puedes marcar la notificación de otro usuario.")
    notification.leido = True
    await notification.save()
    return NotificationPublic.from_notification(notification)


async def mark_all_read(current_user: User) -> None:
    await Notification.find(
        Notification.usuario_id == current_user.id,
        Notification.leido == False,  # noqa: E712
    ).update({"$set": {"leido": True}})
