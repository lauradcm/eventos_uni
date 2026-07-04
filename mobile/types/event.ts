// Tipos espejo de backend/app/schemas/event.py.

export type CategoriaEvento =
  | 'conferencia'
  | 'seminario'
  | 'taller'
  | 'hackathon'
  | 'reunion_rama_estudiantil'
  | 'evento_interuniversitario'
  | 'otro';

export type Modalidad = 'presencial' | 'virtual' | 'hibrido';
export type Visibilidad = 'publico' | 'privado';
export type EstadoEvento = 'borrador' | 'publicado' | 'en_curso' | 'finalizado' | 'cancelado';
export type TipoCampoFormulario = 'texto' | 'numero' | 'seleccion';

export type Coordenadas = { lat: number; lng: number };

export type Ubicacion = {
  direccion?: string | null;
  ciudad?: string | null;
  coordenadas?: Coordenadas | null;
  campus_o_referencia?: string | null;
};

export type CampoFormulario = {
  campo: string;
  tipo: TipoCampoFormulario;
  opciones: string[];
  obligatorio: boolean;
};

export type EventPublic = {
  id: string;
  institucion_id: string;
  creado_por: string;
  titulo: string;
  descripcion: string;
  categoria: CategoriaEvento;
  tags: string[];
  modalidad: Modalidad;
  ubicacion: Ubicacion;
  link_virtual: string | null;
  fecha_hora_inicio: string;
  fecha_hora_fin: string;
  cupo_maximo: number | null;
  inscritos_actuales: number;
  en_espera_actual: number;
  visibilidad: Visibilidad;
  requiere_verificacion_documento: boolean;
  es_pagado: boolean;
  precio_simulado: number | null;
  moneda: string | null;
  imagen_banner_url: string | null;
  formulario_asistencia_campos: CampoFormulario[];
  estado: EstadoEvento;
  motivo_cancelacion: string | null;
  calificacion_promedio: number;
  total_resenas: number;
  created_at: string;
  updated_at: string;
};

export type EventMapItem = {
  id: string;
  titulo: string;
  categoria: CategoriaEvento;
  estado: EstadoEvento;
  es_pagado: boolean;
  fecha_hora_inicio: string;
  ubicacion: Ubicacion;
};

export type CreateEventPayload = {
  titulo: string;
  descripcion: string;
  categoria: CategoriaEvento;
  tags?: string[];
  modalidad: Modalidad;
  ubicacion?: Ubicacion;
  link_virtual?: string | null;
  fecha_hora_inicio: string;
  fecha_hora_fin: string;
  cupo_maximo?: number | null;
  visibilidad?: Visibilidad;
  requiere_verificacion_documento?: boolean;
  es_pagado?: boolean;
  precio_simulado?: number | null;
  moneda?: string | null;
  imagen_banner_url?: string | null;
  formulario_asistencia_campos?: CampoFormulario[];
};

export type UpdateEventPayload = Partial<CreateEventPayload>;

export type ListEventsFilters = {
  categoria?: CategoriaEvento;
  ciudad?: string;
  modalidad?: Modalidad;
  es_pagado?: boolean;
  q?: string;
};

export type CancelEventPayload = {
  motivo: string;
};
