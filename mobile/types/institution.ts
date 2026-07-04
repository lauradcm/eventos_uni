// Tipos espejo de backend/app/schemas/institution.py — mantener sincronizados a mano.
import type { UserPublic } from './auth';

export type TipoInstitucion =
  | 'universidad'
  | 'instituto'
  | 'empresa'
  | 'organizacion_estudiantil'
  | 'otro';

export type EstadoAprobacion = 'pendiente' | 'aprobado' | 'rechazado' | 'suspendido';

export type EstadoActivo = 'activo' | 'eliminado';

export type PermisoStaff =
  | 'crear_eventos'
  | 'gestionar_asistencia'
  | 'ver_reportes'
  | 'gestionar_usuarios';

export type RegisterInstitutionPayload = {
  nombre: string;
  tipo_institucion: TipoInstitucion;
  identificador_legal: string;
  ciudad: string;
  pais: string;
  descripcion?: string | null;
  dominios_correo: string[];
  admin_nombres: string;
  admin_apellidos: string;
  admin_correo: string;
  admin_password: string;
};

export type InstitutionMe = {
  id: string;
  nombre: string;
  tipo_institucion: TipoInstitucion;
  identificador_legal: string;
  ciudad: string;
  pais: string;
  descripcion: string | null;
  logo_url: string | null;
  dominios_correo: string[];
  admin_contacto_id: string;
  estado_aprobacion: EstadoAprobacion;
  motivo_rechazo: string | null;
  aprobado_por: string | null;
  fecha_aprobacion: string | null;
  estado: EstadoActivo;
  created_at: string;
};

export type InstitutionPublic = {
  id: string;
  nombre: string;
  logo_url: string | null;
  descripcion: string | null;
};

export type RegisterInstitutionResponse = {
  institution: InstitutionMe;
  admin: UserPublic;
};

export type UpdateInstitutionPayload = {
  dominios_correo?: string[];
  logo_url?: string | null;
  descripcion?: string | null;
};

export type CreateStaffPayload = {
  nombres: string;
  apellidos: string;
  correo: string;
  password: string;
  permisos: PermisoStaff[];
};

export type UpdateStaffPayload = {
  permisos?: PermisoStaff[];
  activo?: boolean;
};

export type RejectInstitutionPayload = {
  motivo: string;
};
