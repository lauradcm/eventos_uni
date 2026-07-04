"""Orquesta el flujo de verificación de documento — ver product.md CU-03,
CU-32, sección 8.1 pasos 4-5. Usa `document_verification_service` (OCR/match)
+ `core/storage` (guardar imagen) y actualiza `User.documento_verificado`.
"""

from app.core.exceptions import ConflictError, ForbiddenError, NotFoundError
from app.core.storage import save_upload
from app.core.time import utcnow
from app.models.document_verification import DocumentVerification
from app.models.enums import (
    DocumentoVerificado,
    ResultadoVerificacion,
    TipoDocumento,
    TipoNotificacion,
    TipoUsuario,
)
from app.models.user import User
from app.schemas.document_verification import (
    DocumentVerificationPendingItem,
    DocumentVerificationPublic,
    DocumentVerificationStatusResponse,
    RejectVerificationRequest,
)
from app.services import notification_service
from app.services.document_verification_service import get_document_verification_service


async def submit_document(
    current_user: User, tipo_documento: TipoDocumento, imagen_bytes: bytes, filename: str
) -> DocumentVerificationPublic:
    if current_user.tipo_usuario != TipoUsuario.UNIVERSITARIO:
        raise ForbiddenError("Solo usuarios universitarios verifican documento de identidad.")
    if current_user.documento_verificado == DocumentoVerificado.VERIFICADO:
        raise ConflictError("El documento ya está verificado.", code="ALREADY_VERIFIED")

    imagen_url = save_upload(imagen_bytes, filename)
    nombre_registrado = f"{current_user.nombres} {current_user.apellidos}"
    result = await get_document_verification_service().verify(imagen_bytes, nombre_registrado)

    resultado = (
        ResultadoVerificacion.APROBADO_AUTOMATICO
        if result.aprobado
        else ResultadoVerificacion.PENDIENTE_REVISION
    )

    doc = await DocumentVerification(
        usuario_id=current_user.id,
        tipo_documento=tipo_documento,
        imagen_url=imagen_url,
        texto_extraido_ocr=result.texto_extraido,
        nombre_detectado=result.nombre_detectado,
        porcentaje_similitud=result.porcentaje_similitud,
        resultado=resultado,
    ).insert()

    current_user.documento_verificado = (
        DocumentoVerificado.VERIFICADO if result.aprobado else DocumentoVerificado.PENDIENTE
    )
    current_user.updated_at = utcnow()
    await current_user.save()

    # Regla #11: solo se notifica un resultado definitivo (aprobado
    # automático); `pendiente_revision` todavía no es un "resultado".
    if result.aprobado:
        await notification_service.create_and_send(
            current_user.id,
            TipoNotificacion.RESULTADO_VERIFICACION,
            "Documento verificado",
            "Tu documento de identidad fue verificado. Ya puedes inscribirte a eventos que lo "
            "requieran.",
        )

    return DocumentVerificationPublic.from_document(doc)


async def get_status(current_user: User) -> DocumentVerificationStatusResponse:
    last = (
        await DocumentVerification.find(DocumentVerification.usuario_id == current_user.id)
        .sort(-DocumentVerification.created_at)
        .first_or_none()
    )
    return DocumentVerificationStatusResponse(
        documento_verificado=current_user.documento_verificado,
        ultimo_intento=DocumentVerificationPublic.from_document(last) if last else None,
    )


async def list_pending(current_user: User) -> list[DocumentVerificationPendingItem]:
    pending_docs = await DocumentVerification.find(
        DocumentVerification.resultado == ResultadoVerificacion.PENDIENTE_REVISION
    ).to_list()

    items = []
    for doc in pending_docs:
        user = await User.get(doc.usuario_id)
        if user is None or user.institucion_id != current_user.institucion_id:
            continue
        items.append(
            DocumentVerificationPendingItem(
                **DocumentVerificationPublic.from_document(doc).model_dump(),
                usuario_nombres=user.nombres,
                usuario_apellidos=user.apellidos,
                usuario_correo=user.correo,
            )
        )
    return items


async def _get_verification_in_institution(
    current_user: User, verification_id: str
) -> tuple[DocumentVerification, User]:
    doc = await DocumentVerification.get(verification_id)
    if doc is None:
        raise NotFoundError("Verificación no encontrada.")

    user = await User.get(doc.usuario_id)
    if user is None or user.institucion_id != current_user.institucion_id:
        raise ForbiddenError("No puedes revisar verificaciones de otra institución.")

    if doc.resultado != ResultadoVerificacion.PENDIENTE_REVISION:
        raise ConflictError("Solo se puede revisar una verificación en 'pendiente_revision'.")

    return doc, user


async def approve(current_user: User, verification_id: str) -> DocumentVerificationPublic:
    doc, user = await _get_verification_in_institution(current_user, verification_id)

    doc.resultado = ResultadoVerificacion.APROBADO_MANUAL
    doc.revisado_por = current_user.id
    doc.updated_at = utcnow()
    await doc.save()

    user.documento_verificado = DocumentoVerificado.VERIFICADO
    user.updated_at = utcnow()
    await user.save()

    await notification_service.create_and_send(
        user.id,
        TipoNotificacion.RESULTADO_VERIFICACION,
        "Documento verificado",
        "Tu documento de identidad fue verificado. Ya puedes inscribirte a eventos que lo "
        "requieran.",
    )

    return DocumentVerificationPublic.from_document(doc)


async def reject(
    current_user: User, verification_id: str, data: RejectVerificationRequest
) -> DocumentVerificationPublic:
    doc, user = await _get_verification_in_institution(current_user, verification_id)

    doc.resultado = ResultadoVerificacion.RECHAZADO_MANUAL
    doc.revisado_por = current_user.id
    doc.comentario_revision = data.comentario
    doc.updated_at = utcnow()
    await doc.save()

    user.documento_verificado = DocumentoVerificado.RECHAZADO
    user.updated_at = utcnow()
    await user.save()

    await notification_service.create_and_send(
        user.id,
        TipoNotificacion.RESULTADO_VERIFICACION,
        "Documento rechazado",
        f"Tu documento de identidad fue rechazado. Motivo: {data.comentario}",
    )

    return DocumentVerificationPublic.from_document(doc)
