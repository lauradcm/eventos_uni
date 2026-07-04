import { useRouter } from 'expo-router';
import { Pressable, ScrollView, StyleSheet, View } from 'react-native';

import { FloatingTabBar } from '../../components/navigation/FloatingTabBar';
import { Text } from '../../components/ui/Text';
import { useMyRegistrations } from '../../hooks/useMyRegistrations';
import { colors, radius, spacing } from '../../theme/tokens';

const ESTADO_LABEL: Record<string, string> = {
  confirmado: 'Confirmado',
  en_espera: 'En espera',
};

export default function MyCalendarScreen() {
  const router = useRouter();
  const { data, isLoading } = useMyRegistrations();

  const upcoming = (data ?? [])
    .filter(
      (r) =>
        r.estado_inscripcion !== 'cancelado' &&
        new Date(r.event.fecha_hora_inicio).getTime() >= Date.now()
    )
    .sort(
      (a, b) => new Date(a.event.fecha_hora_inicio).getTime() - new Date(b.event.fecha_hora_inicio).getTime()
    );

  const groups = new Map<string, typeof upcoming>();
  for (const reg of upcoming) {
    const key = new Date(reg.event.fecha_hora_inicio).toLocaleDateString('es-PE', {
      weekday: 'long',
      day: 'numeric',
      month: 'long',
    });
    groups.set(key, [...(groups.get(key) ?? []), reg]);
  }

  return (
    <View style={styles.flex}>
    <ScrollView style={styles.flex} contentContainerStyle={styles.container}>
      <Text variant="h1" style={styles.appText}>
        Mi calendario
      </Text>

      {isLoading ? (
        <Text variant="body" style={styles.appTextSecondary}>
          Cargando...
        </Text>
      ) : null}
      {!isLoading && upcoming.length === 0 ? (
        <Text variant="body" style={[styles.appTextSecondary, { marginTop: spacing[5] }]}>
          Aún no tienes eventos inscritos próximos.
        </Text>
      ) : null}

      {Array.from(groups.entries()).map(([fecha, registrations]) => (
        <View key={fecha} style={{ marginTop: spacing[5] }}>
          <Text variant="bodyStrong" style={styles.appTextSecondary}>
            {fecha.toUpperCase()}
          </Text>
          {registrations.map((reg) => (
            <Pressable
              key={reg.id}
              style={styles.card}
              onPress={() => router.push(`/(student)/event/${reg.event.id}`)}
            >
              <Text variant="h2" style={styles.appText}>
                {reg.event.titulo}
              </Text>
              <Text variant="caption" style={styles.appTextSecondary}>
                {new Date(reg.event.fecha_hora_inicio).toLocaleTimeString('es-PE', {
                  hour: '2-digit',
                  minute: '2-digit',
                })}{' '}
                · {ESTADO_LABEL[reg.estado_inscripcion] ?? reg.estado_inscripcion}
                {reg.requiere_pago ? ' · pago pendiente' : ''}
              </Text>
            </Pressable>
          ))}
        </View>
      ))}
    </ScrollView>
    <FloatingTabBar />
    </View>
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
});
