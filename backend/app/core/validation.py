"""Validadores compartidos entre schemas.

`EmailField` reemplaza a `pydantic.EmailStr`: esa clase requiere el paquete
`email-validator`, que no está en requirements.txt (Fase 1 no agrega
dependencias nuevas). Esta es una validación de formato suficiente para el
MVP, no un validador RFC 5322 completo.
"""

import re
from typing import Annotated

from pydantic import AfterValidator

_EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def _validate_email(value: str) -> str:
    value = value.strip().lower()
    if not _EMAIL_RE.match(value):
        raise ValueError("Correo electrónico inválido.")
    return value


EmailField = Annotated[str, AfterValidator(_validate_email)]
