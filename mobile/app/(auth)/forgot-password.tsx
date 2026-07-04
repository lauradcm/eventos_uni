import { useRouter } from 'expo-router';
import { useState } from 'react';
import { Controller, useForm } from 'react-hook-form';
import { StyleSheet, View } from 'react-native';
import { z } from 'zod';

import { Button } from '../../components/ui/Button';
import { Text } from '../../components/ui/Text';
import { TextField } from '../../components/ui/TextField';
import { ApiError, forgotPassword } from '../../services/api';
import { colors, spacing } from '../../theme/tokens';
import { zodResolver } from '../../utils/zodResolver';

const schema = z.object({
  correo: z.string().email('Correo inválido.'),
});

type FormValues = z.infer<typeof schema>;

export default function ForgotPasswordScreen() {
  const router = useRouter();
  const [formError, setFormError] = useState<string | null>(null);
  const {
    control,
    handleSubmit,
    formState: { errors, isSubmitting },
  } = useForm<FormValues>({
    resolver: zodResolver(schema),
    defaultValues: { correo: '' },
  });

  const onSubmit = async (values: FormValues) => {
    setFormError(null);
    try {
      await forgotPassword(values);
      router.push({ pathname: '/(auth)/reset-password', params: { correo: values.correo } });
    } catch (err) {
      setFormError(err instanceof ApiError ? err.message : 'No se pudo enviar el código.');
    }
  };

  return (
    <View style={styles.container}>
      <Text variant="display" style={styles.title}>
        Recuperar contraseña
      </Text>
      <Text variant="body" style={styles.subtitle}>
        Ingresa tu correo y te enviaremos un código para restablecer tu contraseña.
      </Text>

      <Controller
        control={control}
        name="correo"
        render={({ field }) => (
          <TextField
            label="Correo"
            value={field.value}
            onChangeText={field.onChange}
            onBlur={field.onBlur}
            error={errors.correo?.message}
            autoCapitalize="none"
            keyboardType="email-address"
          />
        )}
      />

      {formError ? (
        <Text variant="body" style={styles.formError}>
          {formError}
        </Text>
      ) : null}

      <Button title="Enviar código" onPress={handleSubmit(onSubmit)} loading={isSubmitting} />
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
  formError: {
    color: colors.danger,
    marginBottom: spacing[4],
  },
});
