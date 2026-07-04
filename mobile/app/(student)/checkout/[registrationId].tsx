import { useLocalSearchParams, useRouter } from 'expo-router';
import { CreditCard, Wallet } from 'lucide-react-native';
import { useState } from 'react';
import { Pressable, StyleSheet, View } from 'react-native';

import { Button } from '../../../components/ui/Button';
import { Text } from '../../../components/ui/Text';
import { ApiError, simulatePayment } from '../../../services/api';
import { useAuthStore } from '../../../store/authStore';
import { colors, radius, spacing } from '../../../theme/tokens';
import type { MetodoSimulado } from '../../../types/registration';

const METODOS: { value: MetodoSimulado; label: string; icon: typeof CreditCard }[] = [
  { value: 'tarjeta_simulada', label: 'Tarjeta simulada', icon: CreditCard },
  { value: 'billetera_simulada', label: 'Billetera simulada', icon: Wallet },
];

export default function CheckoutScreen() {
  const { registrationId } = useLocalSearchParams<{ registrationId: string }>();
  const router = useRouter();
  const accessToken = useAuthStore((state) => state.accessToken);
  const [metodo, setMetodo] = useState<MetodoSimulado>('tarjeta_simulada');
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [done, setDone] = useState(false);

  const onPay = async () => {
    if (!accessToken || !registrationId) return;
    setBusy(true);
    setError(null);
    try {
      await simulatePayment(registrationId, { metodo_simulado: metodo }, accessToken);
      setDone(true);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'No se pudo procesar el pago simulado.');
    } finally {
      setBusy(false);
    }
  };

  if (done) {
    return (
      <View style={[styles.flex, styles.centered]}>
        <Text variant="h1" style={styles.appText}>
          Pago simulado confirmado
        </Text>
        <Text variant="body" style={[styles.appTextSecondary, { textAlign: 'center', marginTop: spacing[2] }]}>
          Tu inscripción ya está completamente confirmada.
        </Text>
        <Button
          theme="app"
          title="Ver mi calendario"
          onPress={() => router.replace('/(student)/my-calendar')}
          style={{ marginTop: spacing[5], alignSelf: 'stretch' }}
        />
      </View>
    );
  }

  return (
    <View style={styles.flex}>
      <View style={styles.container}>
        <Text variant="h1" style={styles.appText}>
          Checkout
        </Text>
        <View style={styles.demoNotice}>
          <Text variant="caption" style={{ color: colors.warning }}>
            Pago simulado — modo demo. No se procesa dinero real.
          </Text>
        </View>

        <Text variant="bodyStrong" style={[styles.appText, { marginTop: spacing[5] }]}>
          Método de pago
        </Text>
        {METODOS.map((option) => {
          const Icon = option.icon;
          const active = metodo === option.value;
          return (
            <Pressable
              key={option.value}
              onPress={() => setMetodo(option.value)}
              style={[styles.methodRow, active ? styles.methodRowActive : null]}
            >
              <Icon size={20} color={active ? colors.accent500 : colors.appTextSecondary} />
              <Text variant="body" style={active ? { color: colors.accent500 } : styles.appText}>
                {option.label}
              </Text>
            </Pressable>
          );
        })}

        {error ? (
          <Text variant="body" style={{ color: colors.danger, marginTop: spacing[4] }}>
            {error}
          </Text>
        ) : null}

        <Button
          theme="app"
          title="Pagar (simulado)"
          onPress={onPay}
          loading={busy}
          style={{ marginTop: spacing[6] }}
        />
      </View>
    </View>
  );
}

const styles = StyleSheet.create({
  flex: {
    flex: 1,
    backgroundColor: colors.appBg,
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
  appText: {
    color: colors.appTextPrimary,
  },
  appTextSecondary: {
    color: colors.appTextSecondary,
  },
  demoNotice: {
    backgroundColor: colors.accent100,
    borderRadius: radius.md,
    padding: spacing[3],
    marginTop: spacing[3],
  },
  methodRow: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: spacing[3],
    borderWidth: 1,
    borderColor: colors.appBorder,
    borderRadius: radius.md,
    padding: spacing[4],
    marginTop: spacing[3],
  },
  methodRowActive: {
    borderColor: colors.accent500,
    backgroundColor: colors.accent100,
  },
});
