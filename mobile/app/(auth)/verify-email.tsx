import { useLocalSearchParams, useRouter } from 'expo-router';
import { useState } from 'react';
import { Controller, useForm } from 'react-hook-form';
import { StyleSheet, View } from 'react-native';
import { z } from 'zod';

import { Button } from '../../components/ui/Button';
import { Text } from '../../components/ui/Text';
import { TextField } from '../../components/ui/TextField';
import { ApiError, resendOtp, verifyEmail } from '../../services/api';
import { colors, spacing } from '../../theme/tokens';
import { zodResolver } from '../../utils/zodResolver';

const schema = z.object({
  codigo: z.string().length(6, 'El código tiene 6 dígitos.').regex(/^\d+$/, 'Solo números.'),
});

type FormValues = z.infer<typeof schema>;

export default function VerifyEmailScreen() {
  const router = useRouter();
  const { correo } = useLocalSearchParams<{ correo?: string }>();
  const [formError, setFormError] = useState<string | null>(null);
  const [resendMessage, setResendMessage] = useState<string | null>(null);
  const [resending, setResending] = useState(false);
  const {
    control,
    handleSubmit,
    formState: { errors, isSubmitting },
  } = useForm<FormValues>({
    resolver: zodResolver(schema),
    defaultValues: { codigo: '' },
  });

  const onSubmit = async (values: FormValues) => {
    if (!correo) {
      setFormError('Falta el correo a verificar. Vuelve a intentar el registro.');
      return;
    }
    setFormError(null);
    try {
      await verifyEmail({ correo, codigo: values.codigo });
      router.push({ pathname: '/(auth)/login', params: { correo, verified: '1' } });
    } catch (err) {
      setFormError(err instanceof ApiError ? err.message : 'No se pudo verificar el código.');
    }
  };

  const onResend = async () => {
    if (!correo) return;
    setResendMessage(null);
    setResending(true);
    try {
      await resendOtp({ correo, tipo: 'verificacion_correo' });
      setResendMessage('Enviamos un nuevo código a tu correo.');
    } catch (err) {
      setFormError(err instanceof ApiError ? err.message : 'No se pudo reenviar el código.');
    } finally {
      setResending(false);
    }
  };

  return (
    <View style={styles.container}>
      <Text variant="display" style={styles.title}>
        Verifica tu correo
      </Text>
      <Text variant="body" style={styles.subtitle}>
        Enviamos un código de 6 dígitos a{'\n'}
        {correo ?? 'tu correo institucional'}.
      </Text>

      <Controller
        control={control}
        name="codigo"
        render={({ field }) => (
          <TextField
            label="Código"
            value={field.value}
            onChangeText={field.onChange}
            onBlur={field.onBlur}
            error={errors.codigo?.message}
            keyboardType="number-pad"
            maxLength={6}
            style={styles.codeInput}
          />
        )}
      />

      {formError ? (
        <Text variant="body" style={styles.formError}>
          {formError}
        </Text>
      ) : null}
      {resendMessage ? (
        <Text variant="body" style={styles.resendMessage}>
          {resendMessage}
        </Text>
      ) : null}

      <Button title="Verificar" onPress={handleSubmit(onSubmit)} loading={isSubmitting} />
      <Button
        title="Reenviar código"
        variant="ghost"
        onPress={onResend}
        loading={resending}
        style={styles.resendButton}
      />
    </View>
  );
}

const styles = StyleSheet.create({
  container: {
    flex: 1,
    backgroundColor: colors.heroBg,
    padding: spacing[5],
    paddingTop: spacing[7],
  },
  title: {
    color: colors.heroTextPrimary,
  },
  subtitle: {
    color: colors.heroTextSecondary,
    marginTop: spacing[2],
    marginBottom: spacing[6],
  },
  codeInput: {
    fontSize: 24,
    letterSpacing: 8,
    textAlign: 'center',
  },
  formError: {
    color: colors.danger,
    marginBottom: spacing[4],
  },
  resendMessage: {
    color: colors.success,
    marginBottom: spacing[4],
  },
  resendButton: {
    marginTop: spacing[3],
  },
});
