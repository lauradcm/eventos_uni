"""DTOs para verificación de documento — ver database.md sección 9 y
api.md secciones 2 (`/users/me/document-verification`) y 9 (`/verification`)."""

from datetime import datetime

from pydantic import BaseModel, Field

from app.models.document_verification import DocumentVerification
from app.models.enums import DocumentoVerificado, ResultadoVerificacion, TipoDocumento


class DocumentVerificationPublic(BaseModel):
    id: str
    usuario_id: str
    tipo_documento: TipoDocumento
    imagen_url: str
    texto_extraido_ocr: str | None
    nombre_detectado: str | None
    porcentaje_similitud: float | None
    resultado: ResultadoVerificacion
    revisado_por: str | None
    comentario_revision: str | None
    created_at: datetime
    updated_at: datetime

    @classmethod
    def from_document(cls, doc: DocumentVerification) -> "DocumentVerificationPublic":
        return cls(
            id=str(doc.id),
            usuario_id=str(doc.usuario_id),
            tipo_documento=doc.tipo_documento,
            imagen_url=doc.imagen_url,
            texto_extraido_ocr=doc.texto_extraido_ocr,
            nombre_detectado=doc.nombre_detectado,
            porcentaje_similitud=doc.porcentaje_similitud,
            resultado=doc.resultado,
            revisado_por=str(doc.revisado_por) if doc.revisado_por else None,
            comentario_revision=doc.comentario_revision,
            created_at=doc.created_at,
            updated_at=doc.updated_at,
        )


class DocumentVerificationStatusResponse(BaseModel):
    documento_verificado: DocumentoVerificado
    ultimo_intento: DocumentVerificationPublic | None


class DocumentVerificationPendingItem(DocumentVerificationPublic):
    usuario_nombres: str
    usuario_apellidos: str
    usuario_correo: str


class RejectVerificationRequest(BaseModel):
    comentario: str = Field(min_length=1)
