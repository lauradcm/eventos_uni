import { useQuery } from '@tanstack/react-query';

import { getEvent, listMyRegistrations } from '../services/api';
import { useAuthStore } from '../store/authStore';
import type { EventPublic } from '../types/event';
import type { RegistrationPublic } from '../types/registration';

export type RegistrationWithEvent = RegistrationPublic & { event: EventPublic };

// `RegistrationPublic` solo trae `evento_id` — no hay endpoint batch para
// traer eventos por ids, así que se pide cada evento individualmente (la
// cantidad de inscripciones por usuario es chica, no justifica agregar uno).
export function useMyRegistrations() {
  const accessToken = useAuthStore((state) => state.accessToken);

  return useQuery({
    queryKey: ['registrations', 'me', 'with-events'],
    enabled: !!accessToken,
    queryFn: async (): Promise<RegistrationWithEvent[]> => {
      const registrations = await listMyRegistrations(accessToken!);
      const withEvents = await Promise.all(
        registrations.map(async (registration) => {
          try {
            const event = await getEvent(registration.evento_id, accessToken!);
            return { ...registration, event };
          } catch {
            return null;
          }
        })
      );
      return withEvents.filter((r): r is RegistrationWithEvent => r !== null);
    },
  });
}
