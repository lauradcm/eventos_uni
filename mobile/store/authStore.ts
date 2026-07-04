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
  setSession: (session: { accessToken: string; refreshToken: string; user: UserPublic }) => void;
  setAccessToken: (accessToken: string) => void;
  setUser: (user: UserPublic) => void;
  clearSession: () => void;
};

export const useAuthStore = create<AuthState>((set) => ({
  accessToken: null,
  refreshToken: null,
  user: null,
  setSession: ({ accessToken, refreshToken, user }) => set({ accessToken, refreshToken, user }),
  setAccessToken: (accessToken) => set({ accessToken }),
  setUser: (user) => set({ user }),
  clearSession: () => set({ accessToken: null, refreshToken: null, user: null }),
}));
