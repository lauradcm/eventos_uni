export type TipoEntidadReportada = 'evento' | 'resena' | 'usuario' | 'institucion';

export type CreateAbuseReportPayload = {
  tipo_entidad_reportada: TipoEntidadReportada;
  entidad_id: string;
  motivo: string;
};

export type AbuseReportPublic = {
  id: string;
  reportado_por: string;
  tipo_entidad_reportada: TipoEntidadReportada;
  entidad_id: string;
  motivo: string;
  estado: 'pendiente' | 'revisado_valido' | 'revisado_invalido';
  revisado_por: string | null;
  created_at: string;
  updated_at: string;
};

export type InscripcionesPorFecha = {
  fecha: string;
  cantidad: number;
};

export type EventReport = {
  evento_id: string;
  titulo: string;
  confirmados: number;
  asistieron: number;
  no_asistieron: number;
  show_up_rate: number;
  calificacion_promedio: number;
  total_resenas: number;
  inscripciones_por_fecha: InscripcionesPorFecha[];
};

export type PlatformMetrics = {
  instituciones_activas: number;
  instituciones_pendientes: number;
  eventos_totales: number;
  eventos_publicados: number;
  usuarios_activos: number;
  usuarios_totales: number;
  inscripciones_totales: number;
};
