// Tipos espejo de backend/app/schemas/attendance.py.

export type AttendanceCodePublic = {
  id: string;
  evento_id: string;
  codigo: string;
  activado_por: string;
  fecha_hora_inicio_validez: string;
  fecha_hora_fin_validez: string;
  activo: boolean;
  created_at: string;
  updated_at: string;
};

export type ActivateAttendanceCodePayload = {
  duracion_minutos?: number;
};

export type RedeemAttendanceCodePayload = {
  codigo: string;
};

export type MarkAttendancePayload = {
  asistio: boolean;
};

export type AttendeeTab = 'todos' | 'asistio' | 'no_asistio' | 'en_espera';

export type AttendeePublic = {
  registration_id: string;
  usuario_id: string;
  nombres: string;
  apellidos: string;
  correo: string;
  estado_inscripcion: string;
  estado_asistencia: 'pendiente' | 'asistio' | 'no_asistio' | 'cancelado';
  metodo_validacion: 'codigo' | 'manual' | null;
  fecha_checkin: string | null;
};
