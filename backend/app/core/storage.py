"""Almacenamiento de imágenes — ver CLAUDE.md sección 1.

MOCK/STUB: `STORAGE_PROVIDER=local` guarda el archivo en `backend/uploads/` y
lo sirve como estático desde `/uploads` (montado en `main.py`). `s3`/
`cloudinary` no están implementados todavía — cuando se agreguen, este es el
único punto que hay que cambiar (el resto del código solo conoce
`save_upload` y la URL que devuelve).
"""

import uuid
from pathlib import Path

from app.core.config import get_settings
from app.core.exceptions import AppError

UPLOADS_DIR = Path(__file__).resolve().parent.parent.parent / "uploads"


def save_upload(content: bytes, original_filename: str) -> str:
    """Guarda el archivo y devuelve la URL relativa (`/uploads/<nombre>`)."""
    settings = get_settings()
    if settings.storage_provider != "local":
        raise AppError(
            f"STORAGE_PROVIDER={settings.storage_provider!r} no está implementado todavía "
            "(solo 'local').",
            code="STORAGE_PROVIDER_NOT_IMPLEMENTED",
        )

    UPLOADS_DIR.mkdir(parents=True, exist_ok=True)
    extension = Path(original_filename).suffix or ".bin"
    filename = f"{uuid.uuid4()}{extension}"
    (UPLOADS_DIR / filename).write_bytes(content)
    return f"/uploads/{filename}"
