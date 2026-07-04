import { Check, X } from 'lucide-react-native';
import { useCallback, useEffect, useState } from 'react';
import { Pressable, ScrollView, StyleSheet, View } from 'react-native';

import { PlatformAdminTabs } from '../../components/navigation/PlatformAdminTabs';
import { Button } from '../../components/ui/Button';
import { Text } from '../../components/ui/Text';
import { TextField } from '../../components/ui/TextField';
import {
  ApiError,
  approveInstitution,
  listPendingInstitutions,
  rejectInstitution,
} from '../../services/api';
import { useAuthStore } from '../../store/authStore';
import { colors, radius, spacing } from '../../theme/tokens';
import type { InstitutionMe } from '../../types/institution';

function PendingInstitutionCard({
  institution,
  onResolved,
}: {
  institution: InstitutionMe;
  onResolved: () => void;
}) {
  const accessToken = useAuthStore((state) => state.accessToken);
  const [motivo, setMotivo] = useState('');
  const [showReject, setShowReject] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  const onApprove = async () => {
    if (!accessToken) return;
    setBusy(true);
    setError(null);
    try {
      await approveInstitution(institution.id, accessToken);
      onResolved();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'No se pudo aprobar.');
    } finally {
      setBusy(false);
    }
  };

  const onReject = async () => {
    if (!accessToken || !motivo.trim()) return;
    setBusy(true);
    setError(null);
    try {
      await rejectInstitution(institution.id, { motivo }, accessToken);
      onResolved();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'No se pudo rechazar.');
    } finally {
      setBusy(false);
    }
  };

  return (
    <View style={styles.card}>
      <Text variant="bodyStrong" style={styles.appText}>
        {institution.nombre}
      </Text>
      <Text variant="caption" style={styles.appTextSecondary}>
        {institution.tipo_institucion} · {institution.ciudad}, {institution.pais} ·{' '}
        {institution.identificador_legal}
      </Text>
      <Text variant="caption" style={styles.appTextSecondary}>
        Dominios: {institution.dominios_correo.join(', ')}
      </Text>

      {error ? (
        <Text variant="caption" style={{ color: colors.danger, marginTop: spacing[2] }}>
          {error}
        </Text>
      ) : null}

      {showReject ? (
        <View style={{ marginTop: spacing[3] }}>
          <TextField
            theme="app"
            label="Motivo de rechazo"
            value={motivo}
            onChangeText={setMotivo}
          />
          <Button theme="app" title="Confirmar rechazo" onPress={onReject} loading={busy} />
        </View>
      ) : (
        <View style={styles.actionsRow}>
          <Pressable
            onPress={onApprove}
            disabled={busy}
            style={[styles.actionButton, styles.approveButton]}
          >
            <Check size={18} color="#FFFFFF" />
            <Text variant="button" style={styles.actionTextLight}>
              Aprobar
            </Text>
          </Pressable>
          <Pressable
            onPress={() => setShowReject(true)}
            disabled={busy}
            style={[styles.actionButton, styles.rejectButton]}
          >
            <X size={18} color={colors.danger} />
            <Text variant="button" style={{ color: colors.danger }}>
              Rechazar
            </Text>
          </Pressable>
        </View>
      )}
    </View>
  );
}

export default function InstitutionsAdminScreen() {
  const accessToken = useAuthStore((state) => state.accessToken);
  const [pending, setPending] = useState<InstitutionMe[]>([]);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async () => {
    if (!accessToken) return;
    try {
      const data = await listPendingInstitutions(accessToken);
      setPending(data);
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
    <ScrollView style={styles.flex} contentContainerStyle={styles.container}>
      <Text variant="h1" style={styles.appText}>
        Instituciones pendientes
      </Text>

      {error ? (
        <Text variant="body" style={{ color: colors.danger, marginTop: spacing[4] }}>
          {error}
        </Text>
      ) : null}

      {pending.length === 0 && !error ? (
        <Text variant="body" style={[styles.appTextSecondary, { marginTop: spacing[5] }]}>
          No hay solicitudes pendientes.
        </Text>
      ) : null}

      {pending.map((institution) => (
        <PendingInstitutionCard key={institution.id} institution={institution} onResolved={load} />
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
    marginTop: spacing[5],
    backgroundColor: colors.appSurface,
    borderRadius: radius.lg,
    borderWidth: 1,
    borderColor: colors.appBorder,
    padding: spacing[4],
  },
  actionsRow: {
    flexDirection: 'row',
    gap: spacing[3],
    marginTop: spacing[4],
  },
  actionButton: {
    flex: 1,
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'center',
    gap: spacing[2],
    height: 44,
    borderRadius: radius.pill,
  },
  approveButton: {
    backgroundColor: colors.accent500,
  },
  rejectButton: {
    borderWidth: 1,
    borderColor: colors.danger,
  },
  actionTextLight: {
    color: '#FFFFFF',
  },
});
