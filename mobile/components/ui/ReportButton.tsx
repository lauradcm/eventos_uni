import { Flag } from 'lucide-react-native';
import { useState } from 'react';
import { Modal, Pressable, StyleSheet, View } from 'react-native';

import { Button } from './Button';
import { Text } from './Text';
import { TextField } from './TextField';
import { ApiError, createAbuseReport } from '../../services/api';
import { useAuthStore } from '../../store/authStore';
import { colors, radius, spacing } from '../../theme/tokens';
import type { TipoEntidadReportada } from '../../types/report';

// CU-43 — botón "reportar" reutilizable (evento/reseña/usuario/institución).
export function ReportButton({
  tipoEntidad,
  entidadId,
  theme = 'app',
}: {
  tipoEntidad: TipoEntidadReportada;
  entidadId: string;
  theme?: 'hero' | 'app';
}) {
  const accessToken = useAuthStore((state) => state.accessToken);
  const [open, setOpen] = useState(false);
  const [motivo, setMotivo] = useState('');
  const [error, setError] = useState<string | null>(null);
  const [sent, setSent] = useState(false);
  const [busy, setBusy] = useState(false);
  const isApp = theme === 'app';

  const onSubmit = async () => {
    if (!accessToken || !motivo.trim()) return;
    setBusy(true);
    setError(null);
    try {
      await createAbuseReport(
        { tipo_entidad_reportada: tipoEntidad, entidad_id: entidadId, motivo },
        accessToken
      );
      setSent(true);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'No se pudo enviar el reporte.');
    } finally {
      setBusy(false);
    }
  };

  return (
    <>
      <Pressable onPress={() => setOpen(true)} style={styles.trigger} hitSlop={8}>
        <Flag size={14} color={isApp ? colors.appTextSecondary : colors.heroTextSecondary} />
        <Text
          variant="caption"
          style={{ color: isApp ? colors.appTextSecondary : colors.heroTextSecondary }}
        >
          Reportar
        </Text>
      </Pressable>

      <Modal visible={open} transparent animationType="fade" onRequestClose={() => setOpen(false)}>
        <View style={styles.backdrop}>
          <View style={styles.card}>
            {sent ? (
              <>
                <Text variant="h2" style={styles.appText}>
                  Reporte enviado
                </Text>
                <Text variant="body" style={[styles.appTextSecondary, { marginTop: spacing[2] }]}>
                  El equipo de la plataforma lo revisará.
                </Text>
                <Button
                  theme="app"
                  title="Cerrar"
                  variant="ghost"
                  onPress={() => {
                    setOpen(false);
                    setSent(false);
                    setMotivo('');
                  }}
                  style={{ marginTop: spacing[4] }}
                />
              </>
            ) : (
              <>
                <Text variant="h2" style={styles.appText}>
                  Reportar {tipoEntidad}
                </Text>
                <TextField
                  theme="app"
                  label="Motivo"
                  value={motivo}
                  onChangeText={setMotivo}
                  multiline
                  style={{ marginTop: spacing[3] }}
                />
                {error ? (
                  <Text variant="caption" style={{ color: colors.danger, marginTop: spacing[2] }}>
                    {error}
                  </Text>
                ) : null}
                <View style={styles.actions}>
                  <Button
                    theme="app"
                    title="Cancelar"
                    variant="ghost"
                    onPress={() => setOpen(false)}
                  />
                  <Button theme="app" title="Enviar" loading={busy} onPress={onSubmit} />
                </View>
              </>
            )}
          </View>
        </View>
      </Modal>
    </>
  );
}

const styles = StyleSheet.create({
  trigger: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: spacing[1],
  },
  backdrop: {
    flex: 1,
    backgroundColor: 'rgba(0,0,0,0.4)',
    alignItems: 'center',
    justifyContent: 'center',
    padding: spacing[5],
  },
  card: {
    width: '100%',
    backgroundColor: colors.appSurface,
    borderRadius: radius.lg,
    padding: spacing[5],
  },
  appText: {
    color: colors.appTextPrimary,
  },
  appTextSecondary: {
    color: colors.appTextSecondary,
  },
  actions: {
    flexDirection: 'row',
    justifyContent: 'flex-end',
    gap: spacing[3],
    marginTop: spacing[4],
  },
});
