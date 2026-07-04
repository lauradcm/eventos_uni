// Tipos espejo de backend/app/schemas/{registration,payment}.py.

export type EstadoInscripcion = 'confirmado' | 'en_espera' | 'cancelado';
export type EstadoAsistencia = 'pendiente' | 'asistio' | 'no_asistio' | 'cancelado';
export type MetodoValidacion = 'codigo' | 'manual';

export type RespuestaFormulario = { campo: string; valor: string };

export type RegistrationPublic = {
  id: string;
  usuario_id: string;
  evento_id: string;
  estado_inscripcion: EstadoInscripcion;
  estado_asistencia: EstadoAsistencia;
  metodo_validacion: MetodoValidacion | null;
  validado_por: string | null;
  fecha_checkin: string | null;
  respuestas_formulario: RespuestaFormulario[];
  requiere_pago: boolean;
  pago_id: string | null;
  fecha_registro: string;
  fecha_cancelacion: string | null;
  created_at: string;
  updated_at: string;
};

export type CreateRegistrationPayload = {
  respuestas_formulario?: RespuestaFormulario[];
};

export type MetodoSimulado = 'tarjeta_simulada' | 'billetera_simulada';

export type SimulatePaymentPayload = {
  metodo_simulado?: MetodoSimulado;
};
