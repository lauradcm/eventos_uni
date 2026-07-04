import type {
  AccessTokenResponse,
  ForgotPasswordPayload,
  LoginPayload,
  MessageResponse,
  RegisterPayload,
  RegisterResponse,
  ResendOtpPayload,
  ResetPasswordPayload,
  TokenResponse,
  UserPublic,
  VerifyEmailPayload,
} from '../types/auth';
import type {
  CreateStaffPayload,
  InstitutionMe,
  InstitutionPublic,
  RegisterInstitutionPayload,
  RegisterInstitutionResponse,
  RejectInstitutionPayload,
  UpdateInstitutionPayload,
  UpdateStaffPayload,
} from '../types/institution';

const BASE_URL = process.env.EXPO_PUBLIC_API_BASE_URL ?? 'http://localhost:8000/api/v1';

// El backend expone /health fuera del prefijo /api/v1.
const HEALTH_URL = BASE_URL.replace(/\/api\/v1\/?$/, '') + '/health';

export type HealthResponse = {
  status: string;
  db: 'connected' | 'disconnected';
  environment: string;
};

export async function getHealth(): Promise<HealthResponse> {
  const response = await fetch(HEALTH_URL);
  if (!response.ok) {
    throw new Error(`Health check falló con status ${response.status}`);
  }
  return response.json();
}

// Espeja el formato de error de api.md "Notas transversales": { detail, code }.
export class ApiError extends Error {
  code: string;
  status: number;

  constructor(status: number, detail: string, code: string) {
    super(detail);
    this.status = status;
    this.code = code;
  }
}

async function apiFetch<T>(
  path: string,
  options: { method?: string; body?: unknown; accessToken?: string } = {}
): Promise<T> {
  const headers: Record<string, string> = { 'Content-Type': 'application/json' };
  if (options.accessToken) {
    headers.Authorization = `Bearer ${options.accessToken}`;
  }

  const response = await fetch(`${BASE_URL}${path}`, {
    method: options.method ?? 'POST',
    headers,
    body: options.body !== undefined ? JSON.stringify(options.body) : undefined,
  });

  const text = await response.text();
  const data = text ? JSON.parse(text) : undefined;

  if (!response.ok) {
    throw new ApiError(
      response.status,
      data?.detail ?? 'Ocurrió un error inesperado.',
      data?.code ?? 'UNKNOWN_ERROR'
    );
  }

  return data as T;
}

export function register(payload: RegisterPayload): Promise<RegisterResponse> {
  return apiFetch<RegisterResponse>('/auth/register', { body: payload });
}

export function verifyEmail(payload: VerifyEmailPayload): Promise<MessageResponse> {
  return apiFetch<MessageResponse>('/auth/verify-email', { body: payload });
}

export function resendOtp(payload: ResendOtpPayload): Promise<MessageResponse> {
  return apiFetch<MessageResponse>('/auth/resend-otp', { body: payload });
}

export function login(payload: LoginPayload): Promise<TokenResponse> {
  return apiFetch<TokenResponse>('/auth/login', { body: payload });
}

export function refreshAccessToken(refreshToken: string): Promise<AccessTokenResponse> {
  return apiFetch<AccessTokenResponse>('/auth/refresh', {
    body: { refresh_token: refreshToken },
  });
}

export function forgotPassword(payload: ForgotPasswordPayload): Promise<MessageResponse> {
  return apiFetch<MessageResponse>('/auth/forgot-password', { body: payload });
}

export function resetPassword(payload: ResetPasswordPayload): Promise<MessageResponse> {
  return apiFetch<MessageResponse>('/auth/reset-password', { body: payload });
}

export function logout(refreshToken: string, accessToken: string): Promise<MessageResponse> {
  return apiFetch<MessageResponse>('/auth/logout', {
    body: { refresh_token: refreshToken },
    accessToken,
  });
}

export function getMe(accessToken: string): Promise<UserPublic> {
  return apiFetch<UserPublic>('/users/me', { method: 'GET', accessToken });
}

export function registerInstitution(
  payload: RegisterInstitutionPayload
): Promise<RegisterInstitutionResponse> {
  return apiFetch<RegisterInstitutionResponse>('/institutions', { body: payload });
}

export function getInstitutionPublic(institutionId: string): Promise<InstitutionPublic> {
  return apiFetch<InstitutionPublic>(`/institutions/${institutionId}`, { method: 'GET' });
}

export function getMyInstitution(accessToken: string): Promise<InstitutionMe> {
  return apiFetch<InstitutionMe>('/institutions/me', { method: 'GET', accessToken });
}

export function updateMyInstitution(
  payload: UpdateInstitutionPayload,
  accessToken: string
): Promise<InstitutionMe> {
  return apiFetch<InstitutionMe>('/institutions/me', {
    method: 'PATCH',
    body: payload,
    accessToken,
  });
}

export function listMyStaff(accessToken: string): Promise<UserPublic[]> {
  return apiFetch<UserPublic[]>('/institutions/me/staff', { method: 'GET', accessToken });
}

export function createStaff(
  payload: CreateStaffPayload,
  accessToken: string
): Promise<UserPublic> {
  return apiFetch<UserPublic>('/institutions/me/staff', { body: payload, accessToken });
}

export function updateStaff(
  userId: string,
  payload: UpdateStaffPayload,
  accessToken: string
): Promise<UserPublic> {
  return apiFetch<UserPublic>(`/institutions/me/staff/${userId}`, {
    method: 'PATCH',
    body: payload,
    accessToken,
  });
}

export function listPendingInstitutions(accessToken: string): Promise<InstitutionMe[]> {
  return apiFetch<InstitutionMe[]>('/institutions/pending', { method: 'GET', accessToken });
}

export function approveInstitution(
  institutionId: string,
  accessToken: string
): Promise<InstitutionMe> {
  return apiFetch<InstitutionMe>(`/institutions/${institutionId}/approve`, {
    method: 'PATCH',
    accessToken,
  });
}

export function rejectInstitution(
  institutionId: string,
  payload: RejectInstitutionPayload,
  accessToken: string
): Promise<InstitutionMe> {
  return apiFetch<InstitutionMe>(`/institutions/${institutionId}/reject`, {
    method: 'PATCH',
    body: payload,
    accessToken,
  });
}

export function suspendInstitution(
  institutionId: string,
  accessToken: string
): Promise<InstitutionMe> {
  return apiFetch<InstitutionMe>(`/institutions/${institutionId}/suspend`, {
    method: 'PATCH',
    accessToken,
  });
}
