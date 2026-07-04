// Tipos espejo de backend/app/schemas/document_verification.py.

export type TipoDocumento = 'carnet_universitario' | 'dni';

export type ResultadoVerificacion =
  | 'aprobado_automatico'
  | 'rechazado_automatico'
  | 'pendiente_revision'
  | 'aprobado_manual'
  | 'rechazado_manual';

export type DocumentVerificationPublic = {
  id: string;
  usuario_id: string;
  tipo_documento: TipoDocumento;
  imagen_url: string;
  texto_extraido_ocr: string | null;
  nombre_detectado: string | null;
  porcentaje_similitud: number | null;
  resultado: ResultadoVerificacion;
  revisado_por: string | null;
  comentario_revision: string | null;
  created_at: string;
  updated_at: string;
};

export type DocumentVerificationStatus = {
  documento_verificado: 'pendiente' | 'verificado' | 'rechazado' | 'no_aplica';
  ultimo_intento: DocumentVerificationPublic | null;
};

export type DocumentVerificationPendingItem = DocumentVerificationPublic & {
  usuario_nombres: string;
  usuario_apellidos: string;
  usuario_correo: string;
};

export type RejectVerificationPayload = {
  comentario: string;
};
