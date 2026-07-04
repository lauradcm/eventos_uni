import { Check, X } from 'lucide-react-native';
import { useCallback, useEffect, useState } from 'react';
import { Image, Pressable, ScrollView, StyleSheet, View } from 'react-native';

import { InstitutionHeader } from '../../components/navigation/InstitutionHeader';
import { Button } from '../../components/ui/Button';
import { Text } from '../../components/ui/Text';
import { TextField } from '../../components/ui/TextField';
import {
  ApiError,
  approveVerification,
  listPendingVerifications,
  rejectVerification,
} from '../../services/api';
import { useAuthStore } from '../../store/authStore';
import { colors, radius, spacing } from '../../theme/tokens';
import type { DocumentVerificationPendingItem } from '../../types/documentVerification';

const BASE_URL = (process.env.EXPO_PUBLIC_API_BASE_URL ?? 'http://localhost:8000/api/v1').replace(
  /\/api\/v1\/?$/,
  ''
);

function PendingCard({
  item,
  onResolved,
}: {
  item: DocumentVerificationPendingItem;
  onResolved: () => void;
}) {
  const accessToken = useAuthStore((state) => state.accessToken);
  const [comentario, setComentario] = useState('');
  const [showReject, setShowReject] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  const onApprove = async () => {
    if (!accessToken) return;
    setBusy(true);
    setError(null);
    try {
      await approveVerification(item.id, accessToken);
      onResolved();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'No se pudo aprobar.');
    } finally {
      setBusy(false);
    }
  };

  const onReject = async () => {
    if (!accessToken || !comentario.trim()) return;
    setBusy(true);
    setError(null);
    try {
      await rejectVerification(item.id, { comentario }, accessToken);
      onResolved();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'No se pudo rechazar.');
    } finally {
      setBusy(false);
    }
  };

  return (
    <View style={styles.card}>
      <Image source={{ uri: `${BASE_URL}${item.imagen_url}` }} style={styles.image} />
      <Text variant="bodyStrong" style={styles.appText}>
        {item.usuario_nombres} {item.usuario_apellidos}
      </Text>
      <Text variant="caption" style={styles.appTextSecondary}>
        {item.usuario_correo} · {item.tipo_documento}
      </Text>
      {item.texto_extraido_ocr ? (
        <Text variant="caption" style={styles.appTextSecondary}>
          OCR: {item.texto_extraido_ocr}
        </Text>
      ) : null}
      {item.porcentaje_similitud !== null ? (
        <Text variant="caption" style={styles.appTextSecondary}>
          Similitud: {item.porcentaje_similitud}%
        </Text>
      ) : null}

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
            value={comentario}
            onChangeText={setComentario}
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
            <Text variant="button" style={{ color: '#FFFFFF' }}>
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

export default function VerificationQueueScreen() {
  const accessToken = useAuthStore((state) => state.accessToken);
  const [items, setItems] = useState<DocumentVerificationPendingItem[]>([]);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async () => {
    if (!accessToken) return;
    try {
      const data = await listPendingVerifications(accessToken);
      setItems(data);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'No se pudo cargar la cola.');
    }
  }, [accessToken]);

  useEffect(() => {
    load();
  }, [load]);

  return (
    <View style={styles.flex}>
    <InstitutionHeader title="Cola de verificación" />
    <ScrollView style={styles.flex} contentContainerStyle={styles.container}>
      <Text variant="h1" style={styles.appText}>
        Cola de verificación
      </Text>

      {error ? (
        <Text variant="body" style={{ color: colors.danger, marginTop: spacing[4] }}>
          {error}
        </Text>
      ) : null}

      {items.length === 0 && !error ? (
        <Text variant="body" style={[styles.appTextSecondary, { marginTop: spacing[5] }]}>
          No hay verificaciones pendientes de revisión.
        </Text>
      ) : null}

      {items.map((item) => (
        <PendingCard key={item.id} item={item} onResolved={load} />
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
    marginTop: spacing[5],
    backgroundColor: colors.appSurface,
    borderRadius: radius.lg,
    borderWidth: 1,
    borderColor: colors.appBorder,
    padding: spacing[4],
  },
  image: {
    width: '100%',
    height: 180,
    borderRadius: radius.md,
    marginBottom: spacing[3],
    backgroundColor: colors.appBorder,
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
});
