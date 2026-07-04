import { useRouter } from 'expo-router';
import { useState } from 'react';
import { Controller, useForm } from 'react-hook-form';
import { KeyboardAvoidingView, Platform, ScrollView, StyleSheet, View } from 'react-native';
import { z } from 'zod';

import { Button } from '../../components/ui/Button';
import { Text } from '../../components/ui/Text';
import { TextField } from '../../components/ui/TextField';
import { ApiError, register as registerRequest } from '../../services/api';
import { colors, spacing } from '../../theme/tokens';
import { zodResolver } from '../../utils/zodResolver';

const schema = z.object({
  nombres: z.string().min(1, 'Ingresa tus nombres.'),
  apellidos: z.string().min(1, 'Ingresa tus apellidos.'),
  correo: z.string().email('Correo inválido.'),
  password: z.string().min(8, 'Mínimo 8 caracteres.'),
});

type FormValues = z.infer<typeof schema>;

export default function RegisterScreen() {
  const router = useRouter();
  const [formError, setFormError] = useState<string | null>(null);
  const {
    control,
    handleSubmit,
    formState: { errors, isSubmitting },
  } = useForm<FormValues>({
    resolver: zodResolver(schema),
    defaultValues: { nombres: '', apellidos: '', correo: '', password: '' },
  });

  const onSubmit = async (values: FormValues) => {
    setFormError(null);
    try {
      const response = await registerRequest(values);
      if (response.requiere_verificacion_correo) {
        router.push({ pathname: '/(auth)/verify-email', params: { correo: values.correo } });
      } else {
        router.push({
          pathname: '/(auth)/login',
          params: { correo: values.correo, registered: '1' },
        });
      }
    } catch (err) {
      setFormError(err instanceof ApiError ? err.message : 'No se pudo completar el registro.');
    }
  };

  return (
    <KeyboardAvoidingView
      style={styles.flex}
      behavior={Platform.OS === 'ios' ? 'padding' : undefined}
    >
      <ScrollView contentContainerStyle={styles.container}>
        <Text variant="display" style={styles.title}>
          Crea tu cuenta
        </Text>
        <Text variant="body" style={styles.subtitle}>
          Usa tu correo institucional si quieres ver los eventos privados de tu universidad.
        </Text>

        <Controller
          control={control}
          name="nombres"
          render={({ field }) => (
            <TextField
              label="Nombres"
              value={field.value}
              onChangeText={field.onChange}
              onBlur={field.onBlur}
              error={errors.nombres?.message}
              autoCapitalize="words"
            />
          )}
        />
        <Controller
          control={control}
          name="apellidos"
          render={({ field }) => (
            <TextField
              label="Apellidos"
              value={field.value}
              onChangeText={field.onChange}
              onBlur={field.onBlur}
              error={errors.apellidos?.message}
              autoCapitalize="words"
            />
          )}
        />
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
              placeholder="tu@correo.com"
            />
          )}
        />
        <Controller
          control={control}
          name="password"
          render={({ field }) => (
            <TextField
              label="Contraseña"
              value={field.value}
              onChangeText={field.onChange}
              onBlur={field.onBlur}
              error={errors.password?.message}
              secureTextEntry
            />
          )}
        />

        {formError ? (
          <Text variant="body" style={styles.formError}>
            {formError}
          </Text>
        ) : null}

        <Button title="Registrarme" onPress={handleSubmit(onSubmit)} loading={isSubmitting} />

        <View style={styles.footer}>
          <Text variant="body" style={styles.footerText}>
            ¿Ya tienes cuenta?
          </Text>
          <Text
            variant="bodyStrong"
            style={styles.footerLink}
            onPress={() => router.push('/(auth)/login')}
          >
            Inicia sesión
          </Text>
        </View>
      </ScrollView>
    </KeyboardAvoidingView>
  );
}

const styles = StyleSheet.create({
  flex: {
    flex: 1,
    backgroundColor: colors.heroBg,
  },
  container: {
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
  footer: {
    flexDirection: 'row',
    justifyContent: 'center',
    gap: spacing[2],
    marginTop: spacing[5],
  },
  footerText: {
    color: colors.heroTextSecondary,
  },
  footerLink: {
    color: colors.accent500,
  },
});
