"""DTOs para `/notifications/*` — ver api.md sección 8."""

from datetime import datetime

from pydantic import BaseModel

from app.models.enums import ReferenciaTipo, TipoNotificacion


class NotificationPublic(BaseModel):
    id: str
    tipo: TipoNotificacion
    titulo: str
    mensaje: str
    referencia_tipo: ReferenciaTipo | None
    referencia_id: str | None
    leido: bool
    enviado_push: bool
    created_at: datetime

    @classmethod
    def from_notification(cls, notification) -> "NotificationPublic":
        return cls(
            id=str(notification.id),
            tipo=notification.tipo,
            titulo=notification.titulo,
            mensaje=notification.mensaje,
            referencia_tipo=notification.referencia_tipo,
            referencia_id=str(notification.referencia_id) if notification.referencia_id else None,
            leido=notification.leido,
            enviado_push=notification.enviado_push,
            created_at=notification.created_at,
        )


class PaginatedNotifications(BaseModel):
    items: list[NotificationPublic]
    page: int
    page_size: int
    total: int
    unread_count: int
