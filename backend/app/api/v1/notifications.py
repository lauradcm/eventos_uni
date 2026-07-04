"""Endpoints `/notifications` — ver api.md sección 8."""

from fastapi import APIRouter, Depends, Query, status

from app.dependencies.auth import get_current_user
from app.models.user import User
from app.schemas.notification import NotificationPublic, PaginatedNotifications
from app.services import notification_service

router = APIRouter(prefix="/notifications", tags=["notifications"])


@router.get("/me", response_model=PaginatedNotifications)
async def list_my_notifications(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    current_user: User = Depends(get_current_user),
) -> PaginatedNotifications:
    return await notification_service.list_my_notifications(
        current_user, page=page, page_size=page_size
    )


@router.patch("/{notification_id}/read", response_model=NotificationPublic)
async def mark_read(
    notification_id: str, current_user: User = Depends(get_current_user)
) -> NotificationPublic:
    return await notification_service.mark_read(current_user, notification_id)


@router.patch("/read-all", status_code=status.HTTP_204_NO_CONTENT)
async def mark_all_read(current_user: User = Depends(get_current_user)) -> None:
    await notification_service.mark_all_read(current_user)
