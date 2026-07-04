export type TipoNotificacion =
  | 'recordatorio_evento'
  | 'cambio_evento'
  | 'cancelacion_evento'
  | 'codigo_habilitado'
  | 'resultado_verificacion'
  | 'promocion_lista_espera'
  | 'resena_disponible'
  | 'otro';

export type NotificationPublic = {
  id: string;
  tipo: TipoNotificacion;
  titulo: string;
  mensaje: string;
  referencia_tipo: 'evento' | 'institucion' | null;
  referencia_id: string | null;
  leido: boolean;
  enviado_push: boolean;
  created_at: string;
};

export type PaginatedNotifications = {
  items: NotificationPublic[];
  page: number;
  page_size: number;
  total: number;
  unread_count: number;
};
