import { useQuery } from '@tanstack/react-query';
import { ScrollView, StyleSheet, View } from 'react-native';

import { PlatformAdminTabs } from '../../components/navigation/PlatformAdminTabs';
import { Text } from '../../components/ui/Text';
import { getPlatformMetrics } from '../../services/api';
import { useAuthStore } from '../../store/authStore';
import { colors, radius, spacing } from '../../theme/tokens';

function MetricCard({ label, value }: { label: string; value: number }) {
  return (
    <View style={styles.card}>
      <Text variant="h1" style={styles.appText}>
        {value}
      </Text>
      <Text variant="caption" style={styles.appTextSecondary}>
        {label}
      </Text>
    </View>
  );
}

export default function MetricsScreen() {
  const accessToken = useAuthStore((state) => state.accessToken);

  const { data, isLoading } = useQuery({
    queryKey: ['platform', 'metrics'],
    queryFn: () => getPlatformMetrics(accessToken!),
    enabled: !!accessToken,
  });

  return (
    <View style={styles.flex}>
      <PlatformAdminTabs />
      <ScrollView contentContainerStyle={styles.container}>
        <Text variant="h1" style={styles.appText}>
          Métricas globales
        </Text>
        {isLoading ? (
          <Text variant="body" style={[styles.appTextSecondary, { marginTop: spacing[4] }]}>
            Cargando...
          </Text>
        ) : null}
        {data ? (
          <View style={styles.grid}>
            <MetricCard label="Instituciones activas" value={data.instituciones_activas} />
            <MetricCard label="Instituciones pendientes" value={data.instituciones_pendientes} />
            <MetricCard label="Eventos totales" value={data.eventos_totales} />
            <MetricCard label="Eventos publicados" value={data.eventos_publicados} />
            <MetricCard label="Usuarios activos" value={data.usuarios_activos} />
            <MetricCard label="Usuarios totales" value={data.usuarios_totales} />
            <MetricCard label="Inscripciones totales" value={data.inscripciones_totales} />
          </View>
        ) : null}
      </ScrollView>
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
    paddingBottom: spacing[7],
  },
  appText: {
    color: colors.appTextPrimary,
  },
  appTextSecondary: {
    color: colors.appTextSecondary,
  },
  grid: {
    flexDirection: 'row',
    flexWrap: 'wrap',
    gap: spacing[3],
    marginTop: spacing[5],
  },
  card: {
    width: '47%',
    backgroundColor: colors.appSurface,
    borderRadius: radius.lg,
    borderWidth: 1,
    borderColor: colors.appBorder,
    padding: spacing[4],
    alignItems: 'center',
  },
});
