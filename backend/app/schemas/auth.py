"""DTOs de request/response para `/auth/*` — ver api.md sección 1."""

from pydantic import BaseModel, Field

from app.core.validation import EmailField
from app.models.enums import TipoVerificationCode
from app.schemas.user import UserPublic


class RegisterRequest(BaseModel):
    nombres: str = Field(min_length=1)
    apellidos: str = Field(min_length=1)
    correo: EmailField
    password: str = Field(min_length=8)


class RegisterResponse(BaseModel):
    user: UserPublic
    requiere_verificacion_correo: bool


class VerifyEmailRequest(BaseModel):
    correo: EmailField
    codigo: str = Field(min_length=6, max_length=6)


class ResendOtpRequest(BaseModel):
    correo: EmailField
    tipo: TipoVerificationCode


class LoginRequest(BaseModel):
    correo: EmailField
    password: str


class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"


class RefreshRequest(BaseModel):
    refresh_token: str


class AccessTokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"


class ForgotPasswordRequest(BaseModel):
    correo: EmailField


class ResetPasswordRequest(BaseModel):
    correo: EmailField
    codigo: str = Field(min_length=6, max_length=6)
    nueva_password: str = Field(min_length=8)


class LogoutRequest(BaseModel):
    refresh_token: str


class MessageResponse(BaseModel):
    detail: str
