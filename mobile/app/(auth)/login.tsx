import { useLocalSearchParams, useRouter } from 'expo-router';
import { useState } from 'react';
import { Controller, useForm } from 'react-hook-form';
import { StyleSheet, View } from 'react-native';
import { z } from 'zod';

import { Button } from '../../components/ui/Button';
import { Text } from '../../components/ui/Text';
import { TextField } from '../../components/ui/TextField';
import { ApiError, getMe, getMyInstitution, login as loginRequest } from '../../services/api';
import { useAuthStore } from '../../store/authStore';
import { colors, spacing } from '../../theme/tokens';
import { zodResolver } from '../../utils/zodResolver';

const schema = z.object({
  correo: z.string().email('Correo inválido.'),
  password: z.string().min(1, 'Ingresa tu contraseña.'),
});

type FormValues = z.infer<typeof schema>;

export default function LoginScreen() {
  const router = useRouter();
  const setSession = useAuthStore((state) => state.setSession);
  const params = useLocalSearchParams<{ correo?: string; registered?: string; verified?: string }>();
  const [formError, setFormError] = useState<string | null>(null);
  const {
    control,
    handleSubmit,
    formState: { errors, isSubmitting },
  } = useForm<FormValues>({
    resolver: zodResolver(schema),
    defaultValues: { correo: params.correo ?? '', password: '' },
  });

  const onSubmit = async (values: FormValues) => {
    setFormError(null);
    try {
      const tokens = await loginRequest(values);
      const user = await getMe(tokens.access_token);
      setSession({
        accessToken: tokens.access_token,
        refreshToken: tokens.refresh_token,
        user,
      });

      if (user.rol === 'super_admin') {
        router.replace('/(platform-admin)/institutions');
        return;
      }
      if (user.rol === 'admin_institucion' || user.rol === 'staff_institucion') {
        const institution = await getMyInstitution(tokens.access_token);
        router.replace(
          institution.estado_aprobacion === 'aprobado'
            ? '/(institution)/dashboard'
            : '/(institution)/pending-approval'
        );
        return;
      }
      router.replace('/(student)');
    } catch (err) {
      setFormError(err instanceof ApiError ? err.message : 'No se pudo iniciar sesión.');
    }
  };

  return (
    <View style={styles.container}>
      <Text variant="display" style={styles.title}>
        Bienvenido de vuelta
      </Text>
      <Text variant="body" style={styles.subtitle}>
        Ingresa a tu cuenta para ver tus eventos.
      </Text>

      {params.registered === '1' ? (
        <Text variant="body" style={styles.infoMessage}>
          Cuenta creada. Ya puedes iniciar sesión.
        </Text>
      ) : null}
      {params.verified === '1' ? (
        <Text variant="body" style={styles.infoMessage}>
          Correo verificado correctamente.
        </Text>
      ) : null}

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

      <Text
        variant="body"
        style={styles.forgotLink}
        onPress={() => router.push('/(auth)/forgot-password')}
      >
        Olvidé mi contraseña
      </Text>

      {formError ? (
        <Text variant="body" style={styles.formError}>
          {formError}
        </Text>
      ) : null}

      <Button title="Iniciar sesión" onPress={handleSubmit(onSubmit)} loading={isSubmitting} />

      <View style={styles.footer}>
        <Text variant="body" style={styles.footerText}>
          ¿No tienes cuenta?
        </Text>
        <Text
          variant="bodyStrong"
          style={styles.footerLink}
          onPress={() => router.push('/(auth)/register')}
        >
          Regístrate
        </Text>
      </View>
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
  infoMessage: {
    color: colors.success,
    marginBottom: spacing[4],
  },
  forgotLink: {
    color: colors.accent500,
    textAlign: 'right',
    marginBottom: spacing[5],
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
