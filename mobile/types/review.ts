// Tipos espejo de backend/app/schemas/review.py.

export type EstadoResena = 'activo' | 'oculto_por_moderacion' | 'eliminado';

export type ReviewPublic = {
  id: string;
  usuario_id: string;
  evento_id: string;
  registration_id: string;
  calificacion: number;
  comentario: string | null;
  estado: EstadoResena;
  created_at: string;
  updated_at: string;
  usuario_nombres: string | null;
  usuario_apellidos: string | null;
};

export type PaginatedReviews = {
  items: ReviewPublic[];
  page: number;
  page_size: number;
  total: number;
};

export type CreateReviewPayload = {
  calificacion: number;
  comentario?: string | null;
};

export type UpdateReviewPayload = {
  calificacion?: number;
  comentario?: string | null;
};
