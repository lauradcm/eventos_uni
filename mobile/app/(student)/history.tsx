import { useRouter } from 'expo-router';
import { useState } from 'react';
import { Pressable, ScrollView, StyleSheet, View } from 'react-native';

import { StarRating } from '../../components/reviews/StarRating';
import { Button } from '../../components/ui/Button';
import { Text } from '../../components/ui/Text';
import { TextField } from '../../components/ui/TextField';
import { useMyRegistrations } from '../../hooks/useMyRegistrations';
import { ApiError, createReview } from '../../services/api';
import { useAuthStore } from '../../store/authStore';
import { colors, radius, spacing } from '../../theme/tokens';
import type { RegistrationWithEvent } from '../../hooks/useMyRegistrations';

function ReviewButton({ registration }: { registration: RegistrationWithEvent }) {
  const accessToken = useAuthStore((state) => state.accessToken);
  const [open, setOpen] = useState(false);
  const [calificacion, setCalificacion] = useState(0);
  const [comentario, setComentario] = useState('');
  const [error, setError] = useState<string | null>(null);
  const [sent, setSent] = useState(false);
  const [busy, setBusy] = useState(false);

  if (sent) {
    return (
      <Text variant="caption" style={{ color: colors.success, marginTop: spacing[2] }}>
        Reseña enviada. ¡Gracias!
      </Text>
    );
  }

  if (!open) {
    return (
      <Button
        theme="app"
        variant="ghost"
        title="Calificar"
        onPress={() => setOpen(true)}
        style={{ marginTop: spacing[3] }}
      />
    );
  }

  const onSubmit = async () => {
    if (!accessToken || calificacion === 0) return;
    setBusy(true);
    setError(null);
    try {
      await createReview(
        registration.event.id,
        { calificacion, comentario: comentario || null },
        accessToken
      );
      setSent(true);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'No se pudo enviar la reseña.');
    } finally {
      setBusy(false);
    }
  };

  return (
    <View style={{ marginTop: spacing[3] }}>
      <StarRating value={calificacion} onChange={setCalificacion} />
      <TextField
        theme="app"
        label="Comentario (opcional)"
        value={comentario}
        onChangeText={setComentario}
        multiline
        style={{ marginTop: spacing[2] }}
      />
      {error ? (
        <Text variant="caption" style={{ color: colors.danger }}>
          {error}
        </Text>
      ) : null}
      <Button
        theme="app"
        title="Enviar reseña"
        onPress={onSubmit}
        loading={busy}
        style={{ marginTop: spacing[2] }}
      />
    </View>
  );
}

const ASISTENCIA_LABEL: Record<string, string> = {
  asistio: 'ASISTIÓ',
  no_asistio: 'NO ASISTIÓ',
  pendiente: 'PENDIENTE',
  cancelado: 'CANCELADO',
};

const ASISTENCIA_COLOR: Record<string, string> = {
  asistio: colors.success,
  no_asistio: colors.danger,
  pendiente: colors.appTextSecondary,
  cancelado: colors.appTextSecondary,
};

export default function HistoryScreen() {
  const router = useRouter();
  const { data, isLoading } = useMyRegistrations();

  const past = (data ?? [])
    .filter(
      (r) =>
        r.estado_inscripcion !== 'cancelado' &&
        new Date(r.event.fecha_hora_inicio).getTime() < Date.now()
    )
    .sort(
      (a, b) => new Date(b.event.fecha_hora_inicio).getTime() - new Date(a.event.fecha_hora_inicio).getTime()
    );

  return (
    <ScrollView style={styles.flex} contentContainerStyle={styles.container}>
      <Text variant="h1" style={styles.appText}>
        Historial
      </Text>

      {isLoading ? (
        <Text variant="body" style={styles.appTextSecondary}>
          Cargando...
        </Text>
      ) : null}
      {!isLoading && past.length === 0 ? (
        <Text variant="body" style={[styles.appTextSecondary, { marginTop: spacing[5] }]}>
          Todavía no tienes eventos pasados.
        </Text>
      ) : null}

      {past.map((reg) => (
        <View key={reg.id} style={styles.card}>
          <Pressable onPress={() => router.push(`/(student)/event/${reg.event.id}`)}>
            <View style={styles.badgeRow}>
              <Text
                variant="caption"
                style={{
                  color: ASISTENCIA_COLOR[reg.estado_asistencia] ?? colors.appTextSecondary,
                }}
              >
                {ASISTENCIA_LABEL[reg.estado_asistencia] ?? reg.estado_asistencia}
              </Text>
            </View>
            <Text variant="h2" style={styles.appText}>
              {reg.event.titulo}
            </Text>
            <Text variant="caption" style={styles.appTextSecondary}>
              {new Date(reg.event.fecha_hora_inicio).toLocaleDateString('es-PE', {
                day: 'numeric',
                month: 'long',
                year: 'numeric',
              })}
            </Text>
          </Pressable>
          {reg.estado_asistencia === 'asistio' ? <ReviewButton registration={reg} /> : null}
        </View>
      ))}
    </ScrollView>
  );
}

const styles = StyleSheet.create({
  flex: {
    flex: 1,
    backgroundColor: colors.appBg,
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
    marginTop: spacing[3],
  },
  badgeRow: {
    marginBottom: spacing[2],
  },
});
