"""Documento Beanie `document_verifications` — ver DATABASE.md sección 9."""

from datetime import datetime

from beanie import Document, PydanticObjectId
from pydantic import Field

from app.core.time import utcnow
from app.models.enums import ResultadoVerificacion, TipoDocumento


class DocumentVerification(Document):
    usuario_id: PydanticObjectId
    tipo_documento: TipoDocumento
    imagen_url: str
    texto_extraido_ocr: str | None = None
    nombre_detectado: str | None = None
    porcentaje_similitud: float | None = None
    resultado: ResultadoVerificacion
    revisado_por: PydanticObjectId | None = None
    comentario_revision: str | None = None
    created_at: datetime = Field(default_factory=utcnow)
    updated_at: datetime = Field(default_factory=utcnow)

    class Settings:
        name = "document_verifications"
        indexes = ["usuario_id", "resultado"]
