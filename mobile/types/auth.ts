// Tipos espejo de backend/app/schemas/{auth,user}.py — mantener sincronizados a mano.

export type TipoUsuario = 'publico' | 'universitario';

export type Rol =
  | 'estudiante'
  | 'docente'
  | 'staff_institucion'
  | 'admin_institucion'
  | 'super_admin';

export type DocumentoVerificado = 'pendiente' | 'verificado' | 'rechazado' | 'no_aplica';

export type EstadoCuenta = 'activo' | 'suspendido' | 'eliminado';

export type TipoVerificationCode = 'verificacion_correo' | 'recuperacion_password';

export type UserPublic = {
  id: string;
  nombres: string;
  apellidos: string;
  correo: string;
  tipo_usuario: TipoUsuario;
  rol: Rol;
  institucion_id: string | null;
  permisos: string[];
  correo_verificado: boolean;
  documento_verificado: DocumentoVerificado;
  carrera: string | null;
  ciclo_o_semestre: string | null;
  foto_perfil_url: string | null;
  estado_cuenta: EstadoCuenta;
  expo_push_token: string | null;
  created_at: string;
};

export type RegisterPayload = {
  nombres: string;
  apellidos: string;
  correo: string;
  password: string;
};

export type RegisterResponse = {
  user: UserPublic;
  requiere_verificacion_correo: boolean;
};

export type VerifyEmailPayload = {
  correo: string;
  codigo: string;
};

export type ResendOtpPayload = {
  correo: string;
  tipo: TipoVerificationCode;
};

export type LoginPayload = {
  correo: string;
  password: string;
};

export type TokenResponse = {
  access_token: string;
  refresh_token: string;
  token_type: string;
};

export type AccessTokenResponse = {
  access_token: string;
  token_type: string;
};

export type ForgotPasswordPayload = {
  correo: string;
};

export type ResetPasswordPayload = {
  correo: string;
  codigo: string;
  nueva_password: string;
};

export type MessageResponse = {
  detail: string;
};

export type UpdateProfilePayload = {
  nombres?: string;
  apellidos?: string;
  carrera?: string | null;
  ciclo_o_semestre?: string | null;
  foto_perfil_url?: string | null;
  expo_push_token?: string | null;
};

export type ChangePasswordPayload = {
  password_actual: string;
  password_nueva: string;
};

export type CreateUserPayload = {
  nombres: string;
  apellidos: string;
  correo: string;
  password: string;
  rol: 'estudiante' | 'docente';
  carrera?: string | null;
  ciclo_o_semestre?: string | null;
};

export type ListUsersFilters = {
  rol?: Rol;
  estado_cuenta?: EstadoCuenta;
  q?: string;
};
