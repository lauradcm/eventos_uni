import { useEffect } from 'react';

import { listMyNotifications } from '../services/api';
import { useAuthStore } from '../store/authStore';

// Refresca el punto rojo de "no leídas" (DESIGN.md 6.1) al iniciar sesión y
// cada vez que cambia el usuario autenticado. No hay WebSocket/push local
// para invalidar en tiempo real, así que la pantalla de notificaciones
// también actualiza el store directamente al abrirse o marcar como leída.
export function useUnreadNotificationsBadge() {
  const accessToken = useAuthStore((state) => state.accessToken);
  const setHasUnreadNotifications = useAuthStore((state) => state.setHasUnreadNotifications);

  useEffect(() => {
    if (!accessToken) return;
    let cancelled = false;

    listMyNotifications(accessToken)
      .then((result) => {
        if (!cancelled) setHasUnreadNotifications(result.unread_count > 0);
      })
      .catch(() => {
        // best-effort: si falla, el badge simplemente no se actualiza esta vez.
      });

    return () => {
      cancelled = true;
    };
  }, [accessToken, setHasUnreadNotifications]);
}
