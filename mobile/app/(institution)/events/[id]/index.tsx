import { useQuery, useQueryClient } from '@tanstack/react-query';
import { useLocalSearchParams, useRouter } from 'expo-router';
import { useState } from 'react';
import { ScrollView, StyleSheet, View } from 'react-native';

import { Button } from '../../../../components/ui/Button';
import { Text } from '../../../../components/ui/Text';
import { TextField } from '../../../../components/ui/TextField';
import {
  ApiError,
  cancelEvent,
  duplicateEvent,
  getEvent,
  publishEvent,
} from '../../../../services/api';
import { useAuthStore } from '../../../../store/authStore';
import { colors, radius, spacing } from '../../../../theme/tokens';

export default function EventOrganizerDetailScreen() {
  const { id } = useLocalSearchParams<{ id: string }>();
  const router = useRouter();
  const queryClient = useQueryClient();
  const accessToken = useAuthStore((state) => state.accessToken);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [showCancelForm, setShowCancelForm] = useState(false);
  const [motivo, setMotivo] = useState('');

  const eventQuery = useQuery({
    queryKey: ['events', id],
    queryFn: () => getEvent(id!, accessToken!),
    enabled: !!accessToken && !!id,
  });

  const refresh = () => queryClient.invalidateQueries({ queryKey: ['events', id] });

  const runAction = async (fn: () => Promise<unknown>) => {
    setBusy(true);
    setError(null);
    try {
      await fn();
      refresh();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'La acción falló.');
    } finally {
      setBusy(false);
    }
  };

  const event = eventQuery.data;
  if (!event) {
    return (
      <View style={[styles.flex, styles.centered]}>
        <Text variant="body" style={styles.appTextSecondary}>
          {eventQuery.isLoading ? 'Cargando...' : 'Evento no encontrado.'}
        </Text>
      </View>
    );
  }

  return (
    <ScrollView style={styles.flex} contentContainerStyle={styles.container}>
      <Text variant="h1" style={styles.appText}>
        {event.titulo}
      </Text>
      <Text variant="caption" style={[styles.appTextSecondary, { marginBottom: spacing[4] }]}>
        estado: {event.estado} · {event.visibilidad} · {event.categoria}
      </Text>

      <View style={styles.card}>
        <Text variant="body" style={styles.appTextSecondary}>
          {event.descripcion}
        </Text>
        <Text variant="caption" style={[styles.appTextSecondary, { marginTop: spacing[3] }]}>
          {event.inscritos_actuales}
          {event.cupo_maximo !== null ? `/${event.cupo_maximo}` : ''} inscritos ·{' '}
          {event.en_espera_actual} en espera
        </Text>
      </View>

      {error ? (
        <Text variant="body" style={{ color: colors.danger, marginTop: spacing[3] }}>
          {error}
        </Text>
      ) : null}

      <View style={styles.actions}>
        <Button
          theme="app"
          title="Editar"
          variant="ghost"
          onPress={() =>
            router.push({ pathname: '/(institution)/events/create', params: { eventId: event.id } })
          }
        />
        <Button
          theme="app"
          title="Código de asistencia"
          variant="ghost"
          onPress={() => router.push(`/(institution)/events/${event.id}/attendance-code`)}
        />
        <Button
          theme="app"
          title="Ver asistentes"
          variant="ghost"
          onPress={() => router.push(`/(institution)/events/${event.id}/attendees`)}
        />
        {event.estado === 'borrador' ? (
          <Button
            theme="app"
            title="Publicar"
            loading={busy}
            onPress={() => runAction(() => publishEvent(event.id, accessToken!))}
          />
        ) : null}
        {event.estado !== 'cancelado' ? (
          <Button
            theme="app"
            title="Duplicar"
            variant="ghost"
            loading={busy}
            onPress={() => runAction(() => duplicateEvent(event.id, accessToken!))}
          />
        ) : null}
      </View>

      {event.estado !== 'cancelado' ? (
        showCancelForm ? (
          <View style={styles.card}>
            <TextField
              theme="app"
              label="Motivo de cancelación"
              value={motivo}
              onChangeText={setMotivo}
            />
            <Button
              theme="app"
              variant="danger"
              title="Confirmar cancelación"
              loading={busy}
              onPress={() => runAction(() => cancelEvent(event.id, { motivo }, accessToken!))}
            />
          </View>
        ) : (
          <Button
            theme="app"
            variant="danger"
            title="Cancelar evento"
            onPress={() => setShowCancelForm(true)}
            style={{ marginTop: spacing[4] }}
          />
        )
      ) : (
        <Text variant="body" style={{ color: colors.danger, marginTop: spacing[4] }}>
          Cancelado: {event.motivo_cancelacion}
        </Text>
      )}
    </ScrollView>
  );
}

const styles = StyleSheet.create({
  flex: {
    flex: 1,
    backgroundColor: colors.appBg,
  },
  centered: {
    alignItems: 'center',
    justifyContent: 'center',
  },
  container: {
    padding: spacing[5],
    paddingTop: spacing[7],
    paddingBottom: spacing[7],
  },
  appText: {
    color: colors.appTextPrimary,
  },
  appTextSecondary: {
    color: colors.appTextSecondary,
  },
  card: {
    backgroundColor: colors.appSurface,
    borderRadius: radius.lg,
    borderWidth: 1,
    borderColor: colors.appBorder,
    padding: spacing[4],
    marginTop: spacing[4],
  },
  actions: {
    flexDirection: 'row',
    flexWrap: 'wrap',
    gap: spacing[3],
    marginTop: spacing[4],
  },
});
