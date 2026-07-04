"""Endpoints de reseñas — ver api.md sección 7. Rutas mixtas
(`/events/{id}/reviews` y `/reviews/{id}`), por eso el router no tiene un
único prefijo fijo (se define completo en cada path)."""

from fastapi import APIRouter, Depends, Query, status

from app.dependencies.auth import get_current_user
from app.models.user import User
from app.schemas.review import (
    CreateReviewRequest,
    PaginatedReviews,
    ReviewPublic,
    UpdateReviewRequest,
)
from app.services import review_service

router = APIRouter(tags=["reviews"])


@router.post(
    "/events/{event_id}/reviews", response_model=ReviewPublic, status_code=status.HTTP_201_CREATED
)
async def create_review(
    event_id: str,
    data: CreateReviewRequest,
    current_user: User = Depends(get_current_user),
) -> ReviewPublic:
    return await review_service.create_review(current_user, event_id, data)


@router.get("/events/{event_id}/reviews", response_model=PaginatedReviews)
async def list_reviews_for_event(
    event_id: str,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    _current_user: User = Depends(get_current_user),
) -> PaginatedReviews:
    return await review_service.list_reviews_for_event(event_id, page=page, page_size=page_size)


@router.patch("/reviews/{review_id}", response_model=ReviewPublic)
async def update_review(
    review_id: str,
    data: UpdateReviewRequest,
    current_user: User = Depends(get_current_user),
) -> ReviewPublic:
    return await review_service.update_review(current_user, review_id, data)


@router.delete("/reviews/{review_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_review(review_id: str, current_user: User = Depends(get_current_user)) -> None:
    await review_service.delete_review(current_user, review_id)
