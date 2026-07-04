import { create } from 'zustand';

import type { UserPublic } from '../types/auth';

// LIMITACIÓN ACEPTADA (ver resumen de Fase 1): esto vive solo en memoria, sin
// persistencia entre reinicios de la app. No hay `expo-secure-store` ni
// `@react-native-async-storage/async-storage` instalados (ninguno viene
// transitivamente con el scaffold de Fase 0) y la restricción de esta fase es
// no agregar dependencias nuevas. Si se instala `expo-secure-store` más
// adelante, este store se puede envolver con `zustand/middleware persist` +
// un `StateStorage` adaptado a SecureStore sin cambiar la forma pública de
// `useAuthStore`.
type AuthState = {
  accessToken: string | null;
  refreshToken: string | null;
  user: UserPublic | null;
  // Placeholder hasta que exista el módulo de notificaciones (Fase 9): el
  // FloatingTabBar ya lee este flag para el punto rojo sobre "Perfil"
  // (DESIGN.md 6.1), se conecta de verdad (GET /notifications/me) cuando se
  // implemente ese módulo.
  hasUnreadNotifications: boolean;
  setSession: (session: { accessToken: string; refreshToken: string; user: UserPublic }) => void;
  setAccessToken: (accessToken: string) => void;
  setUser: (user: UserPublic) => void;
  setHasUnreadNotifications: (value: boolean) => void;
  clearSession: () => void;
};

export const useAuthStore = create<AuthState>((set) => ({
  accessToken: null,
  refreshToken: null,
  user: null,
  hasUnreadNotifications: false,
  setSession: ({ accessToken, refreshToken, user }) => set({ accessToken, refreshToken, user }),
  setAccessToken: (accessToken) => set({ accessToken }),
  setUser: (user) => set({ user }),
  setHasUnreadNotifications: (value) => set({ hasUnreadNotifications: value }),
  clearSession: () => set({ accessToken: null, refreshToken: null, user: null }),
}));
