import { useQuery } from '@tanstack/react-query';
import { ScrollView, StyleSheet, View } from 'react-native';

import { InstitutionHeader } from '../../components/navigation/InstitutionHeader';
import { Text } from '../../components/ui/Text';
import { getAgenda, getEventReport } from '../../services/api';
import { useAuthStore } from '../../store/authStore';
import { colors, radius, spacing } from '../../theme/tokens';
import type { EventReport } from '../../types/report';

// api.md solo documenta `GET /events/{id}/report` (por evento), no un
// endpoint de reporte agregado por institución (aunque product.md CU-31 lo
// menciona) — para no inventar una ruta de backend no documentada, este
// reporte de institución se arma agregando del lado del cliente los
// reportes de cada evento de la agenda.
export default function InstitutionReportsScreen() {
  const accessToken = useAuthStore((state) => state.accessToken);

  const agendaQuery = useQuery({
    queryKey: ['events', 'agenda', 'reports'],
    queryFn: () => getAgenda(undefined, accessToken!),
    enabled: !!accessToken,
  });

  const events = agendaQuery.data ?? [];

  const reportsQuery = useQuery({
    queryKey: ['events', 'reports', events.map((e) => e.id)],
    queryFn: () =>
      Promise.all(events.map((event) => getEventReport(event.id, accessToken!))),
    enabled: !!accessToken && events.length > 0,
  });

  const reports = reportsQuery.data ?? [];
  const totalConfirmados = reports.reduce((sum, r) => sum + r.confirmados, 0);
  const totalAsistieron = reports.reduce((sum, r) => sum + r.asistieron, 0);
  const showUpGlobal = totalConfirmados > 0 ? totalAsistieron / totalConfirmados : 0;
  const totalResenas = reports.reduce((sum, r) => sum + r.total_resenas, 0);
  const promedioPonderado =
    totalResenas > 0
      ? reports.reduce((sum, r) => sum + r.calificacion_promedio * r.total_resenas, 0) /
        totalResenas
      : 0;

  return (
    <View style={styles.flex}>
      <InstitutionHeader title="Reportes" />
      <ScrollView contentContainerStyle={styles.container}>
        <View style={styles.summaryRow}>
          <View style={styles.summaryCard}>
            <Text variant="h1" style={styles.appText}>
              {(showUpGlobal * 100).toFixed(0)}%
            </Text>
            <Text variant="caption" style={styles.appTextSecondary}>
              Show-up rate global
            </Text>
          </View>
          <View style={styles.summaryCard}>
            <Text variant="h1" style={styles.appText}>
              {promedioPonderado.toFixed(1)}
            </Text>
            <Text variant="caption" style={styles.appTextSecondary}>
              Calificación promedio
            </Text>
          </View>
          <View style={styles.summaryCard}>
            <Text variant="h1" style={styles.appText}>
              {events.length}
            </Text>
            <Text variant="caption" style={styles.appTextSecondary}>
              Eventos totales
            </Text>
          </View>
        </View>

        <Text variant="h2" style={[styles.appText, { marginTop: spacing[6] }]}>
          Show-up rate por evento
        </Text>
        {reports.map((report: EventReport) => (
          <View key={report.evento_id} style={styles.eventCard}>
            <Text variant="bodyStrong" style={styles.appText}>
              {report.titulo}
            </Text>
            <View style={styles.barTrack}>
              <View style={[styles.barFill, { width: `${Math.round(report.show_up_rate * 100)}%` }]} />
            </View>
            <Text variant="caption" style={styles.appTextSecondary}>
              {report.asistieron}/{report.confirmados} asistieron ·{' '}
              {(report.show_up_rate * 100).toFixed(0)}% · {report.calificacion_promedio.toFixed(1)}/5
              ({report.total_resenas} reseñas)
            </Text>
          </View>
        ))}
        {!agendaQuery.isLoading && events.length === 0 ? (
          <Text variant="body" style={[styles.appTextSecondary, { marginTop: spacing[4] }]}>
            Todavía no hay eventos para reportar.
          </Text>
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
  summaryRow: {
    flexDirection: 'row',
    gap: spacing[3],
  },
  summaryCard: {
    flex: 1,
    backgroundColor: colors.appSurface,
    borderRadius: radius.lg,
    borderWidth: 1,
    borderColor: colors.appBorder,
    padding: spacing[4],
    alignItems: 'center',
  },
  eventCard: {
    backgroundColor: colors.appSurface,
    borderRadius: radius.lg,
    borderWidth: 1,
    borderColor: colors.appBorder,
    padding: spacing[4],
    marginTop: spacing[3],
  },
  barTrack: {
    height: 8,
    borderRadius: radius.pill,
    backgroundColor: colors.appBorder,
    marginTop: spacing[2],
    marginBottom: spacing[2],
    overflow: 'hidden',
  },
  barFill: {
    height: 8,
    borderRadius: radius.pill,
    backgroundColor: colors.accent500,
  },
});
