import { useLocalSearchParams, useRouter } from 'expo-router';
import { useState } from 'react';
import { Controller, useForm } from 'react-hook-form';
import { StyleSheet, View } from 'react-native';
import { z } from 'zod';

import { Button } from '../../components/ui/Button';
import { Text } from '../../components/ui/Text';
import { TextField } from '../../components/ui/TextField';
import { ApiError, resetPassword } from '../../services/api';
import { colors, spacing } from '../../theme/tokens';
import { zodResolver } from '../../utils/zodResolver';

const schema = z.object({
  correo: z.string().email('Correo inválido.'),
  codigo: z.string().length(6, 'El código tiene 6 dígitos.').regex(/^\d+$/, 'Solo números.'),
  nueva_password: z.string().min(8, 'Mínimo 8 caracteres.'),
});

type FormValues = z.infer<typeof schema>;

export default function ResetPasswordScreen() {
  const router = useRouter();
  const { correo } = useLocalSearchParams<{ correo?: string }>();
  const [formError, setFormError] = useState<string | null>(null);
  const {
    control,
    handleSubmit,
    formState: { errors, isSubmitting },
  } = useForm<FormValues>({
    resolver: zodResolver(schema),
    defaultValues: { correo: correo ?? '', codigo: '', nueva_password: '' },
  });

  const onSubmit = async (values: FormValues) => {
    setFormError(null);
    try {
      await resetPassword(values);
      router.replace({ pathname: '/(auth)/login', params: { correo: values.correo } });
    } catch (err) {
      setFormError(err instanceof ApiError ? err.message : 'No se pudo cambiar la contraseña.');
    }
  };

  return (
    <View style={styles.container}>
      <Text variant="display" style={styles.title}>
        Nueva contraseña
      </Text>
      <Text variant="body" style={styles.subtitle}>
        Ingresa el código que te enviamos y tu nueva contraseña.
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
          />
        )}
      />
      <Controller
        control={control}
        name="nueva_password"
        render={({ field }) => (
          <TextField
            label="Nueva contraseña"
            value={field.value}
            onChangeText={field.onChange}
            onBlur={field.onBlur}
            error={errors.nueva_password?.message}
            secureTextEntry
          />
        )}
      />

      {formError ? (
        <Text variant="body" style={styles.formError}>
          {formError}
        </Text>
      ) : null}

      <Button title="Cambiar contraseña" onPress={handleSubmit(onSubmit)} loading={isSubmitting} />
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
