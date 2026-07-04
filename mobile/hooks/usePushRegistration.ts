import Constants from 'expo-constants';
import * as Notifications from 'expo-notifications';
import { useEffect } from 'react';

import { updateProfile } from '../services/api';
import { useAuthStore } from '../store/authStore';

// Best-effort: no hay `eas.projectId` configurado en app.json (no hay cuenta
// EAS todavía en este proyecto), así que `getExpoPushTokenAsync` puede fallar
// en dispositivos reales o en el simulador — se captura sin bloquear el
// login, igual que el backend no falla si `EXPO_ACCESS_TOKEN` no está
// configurado (ver notification_service.py).
export function usePushRegistration() {
  const accessToken = useAuthStore((state) => state.accessToken);
  const user = useAuthStore((state) => state.user);

  useEffect(() => {
    if (!accessToken || !user || user.expo_push_token) return;

    let cancelled = false;

    (async () => {
      try {
        const { status: existingStatus } = await Notifications.getPermissionsAsync();
        let finalStatus = existingStatus;
        if (existingStatus !== 'granted') {
          const { status } = await Notifications.requestPermissionsAsync();
          finalStatus = status;
        }
        if (finalStatus !== 'granted') return;

        const projectId = Constants.expoConfig?.extra?.eas?.projectId;
        const tokenResponse = await Notifications.getExpoPushTokenAsync(
          projectId ? { projectId } : undefined
        );
        if (cancelled) return;

        await updateProfile({ expo_push_token: tokenResponse.data }, accessToken);
      } catch {
        // Sin proyecto EAS o sin dispositivo físico esto falla en muchos
        // entornos de desarrollo — no debe romper el login.
      }
    })();

    return () => {
      cancelled = true;
    };
  }, [accessToken, user]);
}
