import type {
  AccessTokenResponse,
  ChangePasswordPayload,
  CreateUserPayload,
  ForgotPasswordPayload,
  ListUsersFilters,
  LoginPayload,
  MessageResponse,
  RegisterPayload,
  RegisterResponse,
  ResendOtpPayload,
  ResetPasswordPayload,
  TokenResponse,
  UpdateProfilePayload,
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
import type {
  DocumentVerificationPendingItem,
  DocumentVerificationPublic,
  DocumentVerificationStatus,
  RejectVerificationPayload,
  TipoDocumento,
} from '../types/documentVerification';
import type {
  CancelEventPayload,
  CreateEventPayload,
  EventMapItem,
  EventPublic,
  ListEventsFilters,
  UpdateEventPayload,
} from '../types/event';
import type {
  CreateRegistrationPayload,
  RegistrationPublic,
  SimulatePaymentPayload,
} from '../types/registration';
import type {
  ActivateAttendanceCodePayload,
  AttendanceCodePublic,
  AttendeePublic,
  AttendeeTab,
  MarkAttendancePayload,
  RedeemAttendanceCodePayload,
} from '../types/attendance';
import type {
  CreateReviewPayload,
  PaginatedReviews,
  ReviewPublic,
  UpdateReviewPayload,
} from '../types/review';
import type { NotificationPublic, PaginatedNotifications } from '../types/notification';
import type {
  AbuseReportPublic,
  CreateAbuseReportPayload,
  EventReport,
  PlatformMetrics,
} from '../types/report';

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

// Multipart: no fijar 'Content-Type' a mano — fetch/RN arman el boundary solos.
async function apiUpload<T>(
  path: string,
  formData: FormData,
  accessToken: string
): Promise<T> {
  const response = await fetch(`${BASE_URL}${path}`, {
    method: 'POST',
    headers: { Authorization: `Bearer ${accessToken}` },
    body: formData,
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

export function updateProfile(
  payload: UpdateProfilePayload,
  accessToken: string
): Promise<UserPublic> {
  return apiFetch<UserPublic>('/users/me', { method: 'PATCH', body: payload, accessToken });
}

export function changePassword(
  payload: ChangePasswordPayload,
  accessToken: string
): Promise<void> {
  return apiFetch<void>('/users/me/change-password', { body: payload, accessToken });
}

export function deleteAccount(accessToken: string): Promise<void> {
  return apiFetch<void>('/users/me', { method: 'DELETE', accessToken });
}

export function createUser(payload: CreateUserPayload, accessToken: string): Promise<UserPublic> {
  return apiFetch<UserPublic>('/users', { body: payload, accessToken });
}

export function listUsers(
  filters: ListUsersFilters,
  accessToken: string
): Promise<UserPublic[]> {
  const params = new URLSearchParams();
  if (filters.rol) params.set('rol', filters.rol);
  if (filters.estado_cuenta) params.set('estado_cuenta', filters.estado_cuenta);
  if (filters.q) params.set('q', filters.q);
  const qs = params.toString();
  return apiFetch<UserPublic[]>(`/users${qs ? `?${qs}` : ''}`, { method: 'GET', accessToken });
}

export function suspendUser(userId: string, accessToken: string): Promise<UserPublic> {
  return apiFetch<UserPublic>(`/users/${userId}/suspend`, { method: 'PATCH', accessToken });
}

export function submitDocumentVerification(
  tipoDocumento: TipoDocumento,
  photo: { uri: string; name: string; type: string },
  accessToken: string
): Promise<DocumentVerificationPublic> {
  const formData = new FormData();
  formData.append('tipo_documento', tipoDocumento);
  // React Native's fetch acepta este shape de objeto para adjuntar un archivo
  // por URI local sin leerlo a mano en JS.
  formData.append('imagen', {
    uri: photo.uri,
    name: photo.name,
    type: photo.type,
  } as unknown as Blob);

  return apiUpload<DocumentVerificationPublic>(
    '/users/me/document-verification',
    formData,
    accessToken
  );
}

export function getDocumentVerificationStatus(
  accessToken: string
): Promise<DocumentVerificationStatus> {
  return apiFetch<DocumentVerificationStatus>('/users/me/document-verification/status', {
    method: 'GET',
    accessToken,
  });
}

export function listPendingVerifications(
  accessToken: string
): Promise<DocumentVerificationPendingItem[]> {
  return apiFetch<DocumentVerificationPendingItem[]>('/verification/pending', {
    method: 'GET',
    accessToken,
  });
}

export function approveVerification(
  verificationId: string,
  accessToken: string
): Promise<DocumentVerificationPublic> {
  return apiFetch<DocumentVerificationPublic>(`/verification/${verificationId}/approve`, {
    method: 'PATCH',
    accessToken,
  });
}

export function rejectVerification(
  verificationId: string,
  payload: RejectVerificationPayload,
  accessToken: string
): Promise<DocumentVerificationPublic> {
  return apiFetch<DocumentVerificationPublic>(`/verification/${verificationId}/reject`, {
    method: 'PATCH',
    body: payload,
    accessToken,
  });
}

function buildQuery(params: Record<string, string | number | boolean | undefined>): string {
  const search = new URLSearchParams();
  for (const [key, value] of Object.entries(params)) {
    if (value !== undefined) search.set(key, String(value));
  }
  const qs = search.toString();
  return qs ? `?${qs}` : '';
}

export function createEvent(
  payload: CreateEventPayload,
  accessToken: string
): Promise<EventPublic> {
  return apiFetch<EventPublic>('/events', { body: payload, accessToken });
}

export function listEvents(
  filters: ListEventsFilters,
  accessToken: string
): Promise<EventPublic[]> {
  return apiFetch<EventPublic[]>(`/events${buildQuery(filters)}`, {
    method: 'GET',
    accessToken,
  });
}

export function listEventsMap(
  filters: { ciudad?: string },
  accessToken: string
): Promise<EventMapItem[]> {
  return apiFetch<EventMapItem[]>(`/events/map${buildQuery(filters)}`, {
    method: 'GET',
    accessToken,
  });
}

export function getEvent(eventId: string, accessToken: string): Promise<EventPublic> {
  return apiFetch<EventPublic>(`/events/${eventId}`, { method: 'GET', accessToken });
}

export function updateEvent(
  eventId: string,
  payload: UpdateEventPayload,
  accessToken: string
): Promise<EventPublic> {
  return apiFetch<EventPublic>(`/events/${eventId}`, {
    method: 'PATCH',
    body: payload,
    accessToken,
  });
}

export function publishEvent(eventId: string, accessToken: string): Promise<EventPublic> {
  return apiFetch<EventPublic>(`/events/${eventId}/publish`, { method: 'PATCH', accessToken });
}

export function cancelEvent(
  eventId: string,
  payload: CancelEventPayload,
  accessToken: string
): Promise<EventPublic> {
  return apiFetch<EventPublic>(`/events/${eventId}/cancel`, {
    method: 'PATCH',
    body: payload,
    accessToken,
  });
}

export function duplicateEvent(eventId: string, accessToken: string): Promise<EventPublic> {
  return apiFetch<EventPublic>(`/events/${eventId}/duplicate`, { accessToken });
}

export function getAgenda(
  estado: string | undefined,
  accessToken: string
): Promise<EventPublic[]> {
  return apiFetch<EventPublic[]>(`/events/mine/agenda${buildQuery({ estado })}`, {
    method: 'GET',
    accessToken,
  });
}

export function registerToEvent(
  eventId: string,
  payload: CreateRegistrationPayload,
  accessToken: string
): Promise<RegistrationPublic> {
  return apiFetch<RegistrationPublic>(`/events/${eventId}/register`, {
    body: payload,
    accessToken,
  });
}

export function listMyRegistrations(accessToken: string): Promise<RegistrationPublic[]> {
  return apiFetch<RegistrationPublic[]>('/registrations/me', { method: 'GET', accessToken });
}

export function cancelRegistration(
  registrationId: string,
  accessToken: string
): Promise<RegistrationPublic> {
  return apiFetch<RegistrationPublic>(`/registrations/${registrationId}`, {
    method: 'DELETE',
    accessToken,
  });
}

export function simulatePayment(
  registrationId: string,
  payload: SimulatePaymentPayload,
  accessToken: string
): Promise<RegistrationPublic> {
  return apiFetch<RegistrationPublic>(`/registrations/${registrationId}/simulate-payment`, {
    body: payload,
    accessToken,
  });
}

export function activateAttendanceCode(
  eventId: string,
  payload: ActivateAttendanceCodePayload,
  accessToken: string
): Promise<AttendanceCodePublic> {
  return apiFetch<AttendanceCodePublic>(`/events/${eventId}/attendance-code/activate`, {
    body: payload,
    accessToken,
  });
}

export function deactivateAttendanceCode(
  eventId: string,
  accessToken: string
): Promise<AttendanceCodePublic> {
  return apiFetch<AttendanceCodePublic>(`/events/${eventId}/attendance-code/deactivate`, {
    method: 'PATCH',
    accessToken,
  });
}

export function getCurrentAttendanceCode(
  eventId: string,
  accessToken: string
): Promise<AttendanceCodePublic> {
  return apiFetch<AttendanceCodePublic>(`/events/${eventId}/attendance-code/current`, {
    method: 'GET',
    accessToken,
  });
}

export function checkInWithCode(
  registrationId: string,
  payload: RedeemAttendanceCodePayload,
  accessToken: string
): Promise<RegistrationPublic> {
  return apiFetch<RegistrationPublic>(`/registrations/${registrationId}/check-in-code`, {
    body: payload,
    accessToken,
  });
}

export function markAttendance(
  registrationId: string,
  payload: MarkAttendancePayload,
  accessToken: string
): Promise<RegistrationPublic> {
  return apiFetch<RegistrationPublic>(`/registrations/${registrationId}/mark-attendance`, {
    method: 'PATCH',
    body: payload,
    accessToken,
  });
}

export function listAttendees(
  eventId: string,
  tab: AttendeeTab | undefined,
  accessToken: string
): Promise<AttendeePublic[]> {
  const qs = tab && tab !== 'todos' ? `?tab=${tab}` : '';
  return apiFetch<AttendeePublic[]>(`/events/${eventId}/attendees${qs}`, {
    method: 'GET',
    accessToken,
  });
}

export function createReview(
  eventId: string,
  payload: CreateReviewPayload,
  accessToken: string
): Promise<ReviewPublic> {
  return apiFetch<ReviewPublic>(`/events/${eventId}/reviews`, { body: payload, accessToken });
}

export function listReviewsForEvent(
  eventId: string,
  accessToken: string,
  page = 1,
  pageSize = 20
): Promise<PaginatedReviews> {
  return apiFetch<PaginatedReviews>(
    `/events/${eventId}/reviews?page=${page}&page_size=${pageSize}`,
    { method: 'GET', accessToken }
  );
}

export function updateReview(
  reviewId: string,
  payload: UpdateReviewPayload,
  accessToken: string
): Promise<ReviewPublic> {
  return apiFetch<ReviewPublic>(`/reviews/${reviewId}`, {
    method: 'PATCH',
    body: payload,
    accessToken,
  });
}

export function deleteReview(reviewId: string, accessToken: string): Promise<void> {
  return apiFetch<void>(`/reviews/${reviewId}`, { method: 'DELETE', accessToken });
}

export function listMyNotifications(
  accessToken: string,
  page = 1,
  pageSize = 20
): Promise<PaginatedNotifications> {
  return apiFetch<PaginatedNotifications>(
    `/notifications/me?page=${page}&page_size=${pageSize}`,
    { method: 'GET', accessToken }
  );
}

export function markNotificationRead(
  notificationId: string,
  accessToken: string
): Promise<NotificationPublic> {
  return apiFetch<NotificationPublic>(`/notifications/${notificationId}/read`, {
    method: 'PATCH',
    accessToken,
  });
}

export function markAllNotificationsRead(accessToken: string): Promise<void> {
  return apiFetch<void>('/notifications/read-all', { method: 'PATCH', accessToken });
}

export function getEventReport(eventId: string, accessToken: string): Promise<EventReport> {
  return apiFetch<EventReport>(`/events/${eventId}/report`, { method: 'GET', accessToken });
}

export function getPlatformMetrics(accessToken: string): Promise<PlatformMetrics> {
  return apiFetch<PlatformMetrics>('/platform/metrics', { method: 'GET', accessToken });
}

export function createAbuseReport(
  payload: CreateAbuseReportPayload,
  accessToken: string
): Promise<AbuseReportPublic> {
  return apiFetch<AbuseReportPublic>('/abuse-reports', { body: payload, accessToken });
}

export function listAbuseReports(accessToken: string): Promise<AbuseReportPublic[]> {
  return apiFetch<AbuseReportPublic[]>('/abuse-reports', { method: 'GET', accessToken });
}

export function resolveAbuseReport(
  reportId: string,
  valido: boolean,
  accessToken: string
): Promise<AbuseReportPublic> {
  return apiFetch<AbuseReportPublic>(`/abuse-reports/${reportId}/resolve`, {
    method: 'PATCH',
    body: { valido },
    accessToken,
  });
}
