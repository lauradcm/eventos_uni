import { useCallback, useEffect, useState } from 'react';
import { ScrollView, StyleSheet, View } from 'react-native';

import { PlatformAdminTabs } from '../../components/navigation/PlatformAdminTabs';
import { Button } from '../../components/ui/Button';
import { Text } from '../../components/ui/Text';
import { ApiError, listAbuseReports, resolveAbuseReport } from '../../services/api';
import { useAuthStore } from '../../store/authStore';
import { colors, radius, spacing } from '../../theme/tokens';
import type { AbuseReportPublic } from '../../types/report';

function ReportCard({ report, onResolved }: { report: AbuseReportPublic; onResolved: () => void }) {
  const accessToken = useAuthStore((state) => state.accessToken);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  const onResolve = async (valido: boolean) => {
    if (!accessToken) return;
    setBusy(true);
    setError(null);
    try {
      await resolveAbuseReport(report.id, valido, accessToken);
      onResolved();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'No se pudo resolver el reporte.');
    } finally {
      setBusy(false);
    }
  };

  return (
    <View style={styles.card}>
      <Text variant="bodyStrong" style={styles.appText}>
        {report.tipo_entidad_reportada.toUpperCase()} · {report.entidad_id}
      </Text>
      <Text variant="body" style={[styles.appTextSecondary, { marginTop: spacing[1] }]}>
        {report.motivo}
      </Text>
      <Text variant="caption" style={[styles.appTextSecondary, { marginTop: spacing[1] }]}>
        {new Date(report.created_at).toLocaleString('es-PE')}
      </Text>
      {error ? (
        <Text variant="caption" style={{ color: colors.danger, marginTop: spacing[2] }}>
          {error}
        </Text>
      ) : null}
      <View style={styles.actions}>
        <Button
          theme="app"
          variant="ghost"
          title="Marcar inválido"
          loading={busy}
          onPress={() => onResolve(false)}
        />
        <Button
          theme="app"
          variant="danger"
          title="Marcar válido y actuar"
          loading={busy}
          onPress={() => onResolve(true)}
        />
      </View>
    </View>
  );
}

export default function AbuseReportsScreen() {
  const accessToken = useAuthStore((state) => state.accessToken);
  const [reports, setReports] = useState<AbuseReportPublic[]>([]);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async () => {
    if (!accessToken) return;
    try {
      const data = await listAbuseReports(accessToken);
      setReports(data.filter((r) => r.estado === 'pendiente'));
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'No se pudo cargar la lista.');
    }
  }, [accessToken]);

  useEffect(() => {
    load();
  }, [load]);

  return (
    <View style={styles.flex}>
      <PlatformAdminTabs />
      <ScrollView contentContainerStyle={styles.container}>
        <Text variant="h1" style={styles.appText}>
          Reportes de abuso
        </Text>
        {error ? (
          <Text variant="body" style={{ color: colors.danger, marginTop: spacing[3] }}>
            {error}
          </Text>
        ) : null}
        {reports.length === 0 && !error ? (
          <Text variant="body" style={[styles.appTextSecondary, { marginTop: spacing[5] }]}>
            No hay reportes pendientes.
          </Text>
        ) : null}
        {reports.map((report) => (
          <ReportCard key={report.id} report={report} onResolved={load} />
        ))}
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
  card: {
    backgroundColor: colors.appSurface,
    borderRadius: radius.lg,
    borderWidth: 1,
    borderColor: colors.appBorder,
    padding: spacing[4],
    marginTop: spacing[3],
  },
  actions: {
    flexDirection: 'row',
    justifyContent: 'flex-end',
    gap: spacing[3],
    marginTop: spacing[3],
  },
});
