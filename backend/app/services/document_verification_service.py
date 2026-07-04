"""Verificación de identidad por documento — ver product.md CU-03, sección
8.1 pasos 4-5.

MOCK: mientras `OCR_MODE=mock` (default de `.env.example`), no se usa OCR
real — `MockDocumentVerificationService` trata los bytes subidos como si YA
fueran el texto que un OCR habría extraído (decodifica como UTF-8) y aplica
`difflib.SequenceMatcher` (stdlib, sin dependencias nuevas) contra el nombre
registrado. Esto es intencional y tiene una consecuencia real: una foto real
tomada con la cámara (bytes JPEG binarios) casi siempre falla el decode UTF-8
y cae en `pendiente_revision` — es el comportamiento correcto para un mock
sin OCR real (no puede "leer" una foto real). El camino de aprobación
automática se ejercita en tests subiendo bytes de texto plano a propósito.

Cuando `OCR_MODE=tesseract`, `TesseractDocumentVerificationService` usa
`pytesseract`/`Pillow` (ya en requirements.txt) para extraer texto real de la
imagen antes de aplicar el mismo matching por `difflib`.

Solo hay dos resultados posibles del intento automático (coincide con
product.md 8.1: no describe un rechazo automático, solo "coincidencia
suficiente" o "revisión manual"): `aprobado_automatico` o
`pendiente_revision`. `rechazado_automatico` queda definido en el enum
(coincide con database.md) pero esta implementación nunca lo produce.
"""

import io
from abc import ABC, abstractmethod
from dataclasses import dataclass
from difflib import SequenceMatcher

from app.core.config import get_settings

UMBRAL_APROBACION = 0.75


@dataclass
class VerificationResult:
    texto_extraido: str | None
    nombre_detectado: str | None
    porcentaje_similitud: float
    aprobado: bool


def _similitud(texto_extraido: str, nombre_registrado: str) -> float:
    a = texto_extraido.lower().strip()
    b = nombre_registrado.lower().strip()
    return SequenceMatcher(None, a, b).ratio()


class DocumentVerificationService(ABC):
    @abstractmethod
    async def verify(self, imagen_bytes: bytes, nombre_registrado: str) -> VerificationResult: ...


class MockDocumentVerificationService(DocumentVerificationService):
    async def verify(self, imagen_bytes: bytes, nombre_registrado: str) -> VerificationResult:
        try:
            texto_extraido = imagen_bytes.decode("utf-8").strip()
        except UnicodeDecodeError:
            # Bytes binarios reales (foto JPEG/PNG de la cámara): el mock no
            # puede leerlos, así que no hay match posible -> revisión manual.
            return VerificationResult(
                texto_extraido=None, nombre_detectado=None, porcentaje_similitud=0.0, aprobado=False
            )

        ratio = _similitud(texto_extraido, nombre_registrado)
        return VerificationResult(
            texto_extraido=texto_extraido,
            nombre_detectado=texto_extraido,
            porcentaje_similitud=round(ratio * 100, 2),
            aprobado=ratio >= UMBRAL_APROBACION,
        )


class TesseractDocumentVerificationService(DocumentVerificationService):
    async def verify(self, imagen_bytes: bytes, nombre_registrado: str) -> VerificationResult:
        import pytesseract
        from PIL import Image

        imagen = Image.open(io.BytesIO(imagen_bytes))
        texto_extraido = pytesseract.image_to_string(imagen).strip()

        ratio = _similitud(texto_extraido, nombre_registrado) if texto_extraido else 0.0
        return VerificationResult(
            texto_extraido=texto_extraido or None,
            nombre_detectado=texto_extraido or None,
            porcentaje_similitud=round(ratio * 100, 2),
            aprobado=ratio >= UMBRAL_APROBACION,
        )


def get_document_verification_service() -> DocumentVerificationService:
    settings = get_settings()
    if settings.ocr_mode == "tesseract":
        return TesseractDocumentVerificationService()
    return MockDocumentVerificationService()
