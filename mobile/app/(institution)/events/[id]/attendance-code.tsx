import { useQuery, useQueryClient } from '@tanstack/react-query';
import { useLocalSearchParams } from 'expo-router';
import { useEffect, useState } from 'react';
import { StyleSheet, View } from 'react-native';

import { Button } from '../../../../components/ui/Button';
import { Text } from '../../../../components/ui/Text';
import {
  ApiError,
  activateAttendanceCode,
  deactivateAttendanceCode,
  getCurrentAttendanceCode,
} from '../../../../services/api';
import { useAuthStore } from '../../../../store/authStore';
import { colors, spacing } from '../../../../theme/tokens';

function useCountdown(target: string | undefined) {
  const [remainingMs, setRemainingMs] = useState(0);

  useEffect(() => {
    if (!target) {
      setRemainingMs(0);
      return;
    }
    const update = () => setRemainingMs(Math.max(0, new Date(target).getTime() - Date.now()));
    update();
    const interval = setInterval(update, 1000);
    return () => clearInterval(interval);
  }, [target]);

  const totalSeconds = Math.floor(remainingMs / 1000);
  const minutes = Math.floor(totalSeconds / 60);
  const seconds = totalSeconds % 60;
  return { remainingMs, label: `${minutes}:${seconds.toString().padStart(2, '0')}` };
}

export default function AttendanceCodeScreen() {
  const { id } = useLocalSearchParams<{ id: string }>();
  const queryClient = useQueryClient();
  const accessToken = useAuthStore((state) => state.accessToken);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  const codeQuery = useQuery({
    queryKey: ['attendance-code', id],
    queryFn: () => getCurrentAttendanceCode(id!, accessToken!),
    enabled: !!accessToken && !!id,
    retry: false,
  });

  const code = codeQuery.isError ? undefined : codeQuery.data;
  const { remainingMs, label } = useCountdown(code?.fecha_hora_fin_validez);
  const expired = !!code && remainingMs <= 0;

  const refresh = () => queryClient.invalidateQueries({ queryKey: ['attendance-code', id] });

  const onActivate = async () => {
    if (!accessToken || !id) return;
    setBusy(true);
    setError(null);
    try {
      await activateAttendanceCode(id, { duracion_minutos: 15 }, accessToken);
      refresh();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'No se pudo activar el código.');
    } finally {
      setBusy(false);
    }
  };

  const onDeactivate = async () => {
    if (!accessToken || !id) return;
    setBusy(true);
    setError(null);
    try {
      await deactivateAttendanceCode(id, accessToken);
      refresh();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'No se pudo desactivar el código.');
    } finally {
      setBusy(false);
    }
  };

  return (
    <View style={[styles.flex, styles.centered]}>
      <Text variant="caption" style={styles.heroTextSecondary}>
        CÓDIGO DE ASISTENCIA
      </Text>

      {code && !expired ? (
        <>
          <Text variant="display" style={styles.codeText}>
            {code.codigo}
          </Text>
          <Text variant="h2" style={styles.heroTextSecondary}>
            {label}
          </Text>
          <Button
            title="Regenerar"
            onPress={onActivate}
            loading={busy}
            style={{ marginTop: spacing[6], alignSelf: 'stretch' }}
          />
          <Button
            title="Desactivar"
            variant="ghost"
            onPress={onDeactivate}
            loading={busy}
            style={{ marginTop: spacing[3], alignSelf: 'stretch' }}
          />
        </>
      ) : (
        <>
          <Text
            variant="body"
            style={[styles.heroTextSecondary, { textAlign: 'center', marginTop: spacing[3] }]}
          >
            No hay un código activo en este momento.
          </Text>
          <Button
            title="Activar código (15 min)"
            onPress={onActivate}
            loading={busy}
            style={{ marginTop: spacing[6], alignSelf: 'stretch' }}
          />
        </>
      )}

      {error ? (
        <Text variant="body" style={{ color: colors.danger, marginTop: spacing[4] }}>
          {error}
        </Text>
      ) : null}
    </View>
  );
}

const styles = StyleSheet.create({
  flex: {
    flex: 1,
    backgroundColor: colors.heroBg,
  },
  centered: {
    alignItems: 'center',
    justifyContent: 'center',
    padding: spacing[6],
  },
  heroTextSecondary: {
    color: colors.heroTextSecondary,
  },
  codeText: {
    color: colors.accent500,
    fontSize: 64,
    lineHeight: 72,
    letterSpacing: 8,
    marginTop: spacing[3],
  },
});
