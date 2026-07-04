import { useRouter } from 'expo-router';
import { Pressable, ScrollView, StyleSheet, View } from 'react-native';

import { Text } from '../../components/ui/Text';
import { useMyRegistrations } from '../../hooks/useMyRegistrations';
import { colors, radius, spacing } from '../../theme/tokens';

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
        <Pressable
          key={reg.id}
          style={styles.card}
          onPress={() => router.push(`/(student)/event/${reg.event.id}`)}
        >
          <View style={styles.badgeRow}>
            <Text
              variant="caption"
              style={{ color: ASISTENCIA_COLOR[reg.estado_asistencia] ?? colors.appTextSecondary }}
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
