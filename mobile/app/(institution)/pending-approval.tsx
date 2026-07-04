import { useRouter } from 'expo-router';
import { Clock } from 'lucide-react-native';
import { useCallback, useEffect, useState } from 'react';
import { StyleSheet, View } from 'react-native';

import { Button } from '../../components/ui/Button';
import { Text } from '../../components/ui/Text';
import { ApiError, getMyInstitution, logout as logoutRequest } from '../../services/api';
import { useAuthStore } from '../../store/authStore';
import { colors, spacing } from '../../theme/tokens';
import type { InstitutionMe } from '../../types/institution';

export default function PendingApprovalScreen() {
  const router = useRouter();
  const { accessToken, refreshToken, clearSession } = useAuthStore();
  const [institution, setInstitution] = useState<InstitutionMe | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);

  const load = useCallback(async () => {
    if (!accessToken) {
      router.replace('/(auth)/login');
      return;
    }
    setLoading(true);
    setError(null);
    try {
      const data = await getMyInstitution(accessToken);
      setInstitution(data);
      if (data.estado_aprobacion === 'aprobado') {
        router.replace('/(institution)/dashboard');
      }
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'No se pudo consultar el estado.');
    } finally {
      setLoading(false);
    }
  }, [accessToken, router]);

  useEffect(() => {
    load();
  }, [load]);

  const onLogout = async () => {
    if (accessToken && refreshToken) {
      try {
        await logoutRequest(refreshToken, accessToken);
      } catch {
        // seguimos limpiando la sesión local aunque el request falle.
      }
    }
    clearSession();
    router.replace('/(auth)/login');
  };

  const statusMessage = (() => {
    if (!institution) return null;
    switch (institution.estado_aprobacion) {
      case 'pendiente':
        return 'Tu institución está en revisión por el equipo de UniEventos. Te avisaremos apenas se apruebe.';
      case 'rechazado':
        return `Tu solicitud fue rechazada.${institution.motivo_rechazo ? ` Motivo: ${institution.motivo_rechazo}` : ''}`;
      case 'suspendido':
        return 'Tu institución está suspendida. Contacta a soporte para más información.';
      default:
        return null;
    }
  })();

  return (
    <View style={styles.container}>
      <Clock size={40} strokeWidth={1.5} color={colors.heroTextPrimary} />
      <Text variant="h1" style={styles.title}>
        {institution?.nombre ?? 'Tu institución'}
      </Text>

      {loading ? (
        <Text variant="body" style={styles.subtitle}>
          Consultando estado...
        </Text>
      ) : (
        <Text variant="body" style={styles.subtitle}>
          {statusMessage ?? error ?? ''}
        </Text>
      )}

      <Button title="Actualizar estado" onPress={load} style={styles.button} />
      <Button title="Cerrar sesión" variant="ghost" onPress={onLogout} style={styles.button} />
    </View>
  );
}

const styles = StyleSheet.create({
  container: {
    flex: 1,
    backgroundColor: colors.heroBg,
    alignItems: 'center',
    justifyContent: 'center',
    padding: spacing[6],
  },
  title: {
    color: colors.heroTextPrimary,
    marginTop: spacing[4],
    textAlign: 'center',
  },
  subtitle: {
    color: colors.heroTextSecondary,
    marginTop: spacing[2],
    marginBottom: spacing[6],
    textAlign: 'center',
  },
  button: {
    marginTop: spacing[3],
    alignSelf: 'stretch',
  },
});
