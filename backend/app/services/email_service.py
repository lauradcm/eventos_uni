"""Envío de correo (OTP). Interfaz abstracta + implementación mock.

MOCK: mientras `EMAIL_PROVIDER_API_KEY` esté vacía (default en `.env.example`),
`get_email_service()` retorna `MockEmailService`, que no envía ningún correo
real — solo imprime el código en el log del backend con el prefijo
`# MOCK EMAIL:`. El día que se configure un proveedor real (Resend/SendGrid/SES),
se agrega una clase `RealEmailService(EmailService)` acá y se conecta en el
factory de abajo; el resto del código (auth_service) no cambia porque solo
depende de la interfaz `EmailService`.
"""

import sys
from abc import ABC, abstractmethod

from app.core.config import get_settings


class EmailService(ABC):
    @abstractmethod
    async def send_otp(self, correo: str, codigo: str) -> None: ...


class MockEmailService(EmailService):
    async def send_otp(self, correo: str, codigo: str) -> None:
        print(f"# MOCK EMAIL: OTP {codigo} para {correo}", file=sys.stderr)


def get_email_service() -> EmailService:
    settings = get_settings()
    if not settings.email_provider_api_key:
        return MockEmailService()
    # TODO: cuando se configure EMAIL_PROVIDER_API_KEY, conectar un
    # RealEmailService(EmailService) acá (Resend/SendGrid/SES).
    return MockEmailService()
