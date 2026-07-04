"""Endpoints `/auth` — ver api.md sección 1. Solo validan input y llaman al service."""

from fastapi import APIRouter, Depends, status

from app.dependencies.auth import get_current_user
from app.models.user import User
from app.schemas.auth import (
    AccessTokenResponse,
    ForgotPasswordRequest,
    LoginRequest,
    LogoutRequest,
    MessageResponse,
    RefreshRequest,
    RegisterRequest,
    RegisterResponse,
    ResendOtpRequest,
    ResetPasswordRequest,
    TokenResponse,
    VerifyEmailRequest,
)
from app.services import auth_service

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/register", response_model=RegisterResponse, status_code=status.HTTP_201_CREATED)
async def register(data: RegisterRequest) -> RegisterResponse:
    return await auth_service.register(data)


@router.post("/verify-email", response_model=MessageResponse)
async def verify_email(data: VerifyEmailRequest) -> MessageResponse:
    return await auth_service.verify_email(data)


@router.post("/resend-otp", response_model=MessageResponse)
async def resend_otp(data: ResendOtpRequest) -> MessageResponse:
    return await auth_service.resend_otp(data)


@router.post("/login", response_model=TokenResponse)
async def login(data: LoginRequest) -> TokenResponse:
    return await auth_service.login(data)


@router.post("/refresh", response_model=AccessTokenResponse)
async def refresh(data: RefreshRequest) -> AccessTokenResponse:
    return await auth_service.refresh(data)


@router.post("/forgot-password", response_model=MessageResponse)
async def forgot_password(data: ForgotPasswordRequest) -> MessageResponse:
    return await auth_service.forgot_password(data)


@router.post("/reset-password", response_model=MessageResponse)
async def reset_password(data: ResetPasswordRequest) -> MessageResponse:
    return await auth_service.reset_password(data)


@router.post("/logout", response_model=MessageResponse)
async def logout(
    data: LogoutRequest, current_user: User = Depends(get_current_user)
) -> MessageResponse:
    return await auth_service.logout(data, current_user)
