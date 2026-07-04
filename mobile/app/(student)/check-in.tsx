import { useQuery } from '@tanstack/react-query';
import { CheckCircle2, XCircle } from 'lucide-react-native';
import { useState } from 'react';
import { Pressable, ScrollView, StyleSheet, View } from 'react-native';

import { Button } from '../../components/ui/Button';
import { Text } from '../../components/ui/Text';
import { TextField } from '../../components/ui/TextField';
import { ApiError, checkInWithCode, listMyRegistrations } from '../../services/api';
import { useAuthStore } from '../../store/authStore';
import { colors, radius, spacing } from '../../theme/tokens';
import type { RegistrationPublic } from '../../types/registration';

export default function CheckInScreen() {
  const accessToken = useAuthStore((state) => state.accessToken);
  const [selected, setSelected] = useState<RegistrationPublic | null>(null);
  const [codigo, setCodigo] = useState('');
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState(false);
  const [busy, setBusy] = useState(false);

  const registrationsQuery = useQuery({
    queryKey: ['registrations', 'me', 'checkin'],
    queryFn: () => listMyRegistrations(accessToken!),
    enabled: !!accessToken,
  });

  const pendientes = (registrationsQuery.data ?? []).filter(
    (r) => r.estado_inscripcion === 'confirmado' && r.estado_asistencia === 'pendiente'
  );

  const onSubmit = async () => {
    if (!accessToken || !selected) return;
    setBusy(true);
    setError(null);
    try {
      await checkInWithCode(selected.id, { codigo }, accessToken);
      setSuccess(true);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'Código incorrecto o expirado.');
    } finally {
      setBusy(false);
    }
  };

  if (success) {
    return (
      <View style={[styles.flex, styles.centered]}>
        <CheckCircle2 size={48} color={colors.success} />
        <Text variant="h1" style={[styles.heroText, { marginTop: spacing[4] }]}>
          Asistencia registrada
        </Text>
      </View>
    );
  }

  if (!selected) {
    return (
      <ScrollView style={styles.flex} contentContainerStyle={styles.container}>
        <Text variant="h1" style={styles.heroText}>
          Ingresa el código
        </Text>
        <Text variant="body" style={[styles.heroTextSecondary, { marginTop: spacing[2] }]}>
          Elige el evento donde estás para ingresar el código de asistencia.
        </Text>
        {pendientes.length === 0 ? (
          <Text variant="body" style={[styles.heroTextSecondary, { marginTop: spacing[5] }]}>
            No tienes eventos confirmados pendientes de check-in.
          </Text>
        ) : null}
        {pendientes.map((reg) => (
          <Pressable key={reg.id} style={styles.card} onPress={() => setSelected(reg)}>
            <Text variant="body" style={styles.heroText}>
              Evento {reg.evento_id}
            </Text>
          </Pressable>
        ))}
      </ScrollView>
    );
  }

  return (
    <View style={[styles.flex, styles.centered]}>
      <Text variant="h1" style={styles.heroText}>
        Código de acceso
      </Text>
      <TextField
        label="Código"
        value={codigo}
        onChangeText={(v) => {
          setCodigo(v);
          setError(null);
        }}
        autoCapitalize="characters"
        maxLength={6}
        style={styles.codeInput}
      />
      {error ? (
        <View style={styles.errorRow}>
          <XCircle size={18} color={colors.danger} />
          <Text variant="body" style={{ color: colors.danger }}>
            {error}
          </Text>
        </View>
      ) : null}
      <Button
        title="Confirmar"
        onPress={onSubmit}
        loading={busy}
        style={{ marginTop: spacing[5], alignSelf: 'stretch' }}
      />
      <Button
        title="Elegir otro evento"
        variant="ghost"
        onPress={() => setSelected(null)}
        style={{ marginTop: spacing[3], alignSelf: 'stretch' }}
      />
    </View>
  );
}

const styles = StyleSheet.create({
  flex: {
    flex: 1,
    backgroundColor: colors.heroBg,
  },
  centered: {
    alignItems: 'center',
    justifyContent: 'center',
    padding: spacing[6],
  },
  container: {
    padding: spacing[5],
    paddingTop: spacing[7],
  },
  heroText: {
    color: colors.heroTextPrimary,
  },
  heroTextSecondary: {
    color: colors.heroTextSecondary,
  },
  card: {
    backgroundColor: colors.heroSurface,
    borderRadius: radius.lg,
    padding: spacing[4],
    marginTop: spacing[3],
  },
  codeInput: {
    fontSize: 28,
    letterSpacing: 10,
    textAlign: 'center',
    marginTop: spacing[5],
  },
  errorRow: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: spacing[2],
    marginTop: spacing[3],
  },
});
