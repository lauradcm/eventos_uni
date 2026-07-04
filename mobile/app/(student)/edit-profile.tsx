import { useRouter } from 'expo-router';
import { useState } from 'react';
import { Controller, useForm } from 'react-hook-form';
import { ScrollView, StyleSheet, View } from 'react-native';
import { z } from 'zod';

import { Button } from '../../components/ui/Button';
import { Text } from '../../components/ui/Text';
import { TextField } from '../../components/ui/TextField';
import { ApiError, changePassword, updateProfile } from '../../services/api';
import { useAuthStore } from '../../store/authStore';
import { colors, radius, spacing } from '../../theme/tokens';
import { zodResolver } from '../../utils/zodResolver';

const profileSchema = z.object({
  nombres: z.string().min(1, 'Ingresa tus nombres.'),
  apellidos: z.string().min(1, 'Ingresa tus apellidos.'),
  carrera: z.string().optional(),
  ciclo_o_semestre: z.string().optional(),
});

type ProfileFormValues = z.infer<typeof profileSchema>;

const passwordSchema = z.object({
  password_actual: z.string().min(1, 'Ingresa tu contraseña actual.'),
  password_nueva: z.string().min(8, 'Mínimo 8 caracteres.'),
});

type PasswordFormValues = z.infer<typeof passwordSchema>;

export default function EditProfileScreen() {
  const router = useRouter();
  const { user, accessToken, setUser } = useAuthStore();
  const [profileError, setProfileError] = useState<string | null>(null);
  const [profileSaved, setProfileSaved] = useState(false);
  const [passwordError, setPasswordError] = useState<string | null>(null);
  const [passwordSaved, setPasswordSaved] = useState(false);

  const profileForm = useForm<ProfileFormValues>({
    resolver: zodResolver(profileSchema),
    defaultValues: {
      nombres: user?.nombres ?? '',
      apellidos: user?.apellidos ?? '',
      carrera: user?.carrera ?? '',
      ciclo_o_semestre: user?.ciclo_o_semestre ?? '',
    },
  });

  const passwordForm = useForm<PasswordFormValues>({
    resolver: zodResolver(passwordSchema),
    defaultValues: { password_actual: '', password_nueva: '' },
  });

  if (!user) {
    router.replace('/(auth)/login');
    return null;
  }

  const onSaveProfile = async (values: ProfileFormValues) => {
    if (!accessToken) return;
    setProfileError(null);
    setProfileSaved(false);
    try {
      const updated = await updateProfile(
        {
          nombres: values.nombres,
          apellidos: values.apellidos,
          carrera: values.carrera || null,
          ciclo_o_semestre: values.ciclo_o_semestre || null,
        },
        accessToken
      );
      setUser(updated);
      setProfileSaved(true);
    } catch (err) {
      setProfileError(err instanceof ApiError ? err.message : 'No se pudo guardar.');
    }
  };

  const onChangePassword = async (values: PasswordFormValues) => {
    if (!accessToken) return;
    setPasswordError(null);
    setPasswordSaved(false);
    try {
      await changePassword(values, accessToken);
      passwordForm.reset();
      setPasswordSaved(true);
    } catch (err) {
      setPasswordError(err instanceof ApiError ? err.message : 'No se pudo cambiar la contraseña.');
    }
  };

  return (
    <ScrollView style={styles.flex} contentContainerStyle={styles.container}>
      <Text variant="h1" style={styles.appText}>
        Editar perfil
      </Text>

      <View style={styles.card}>
        <Controller
          control={profileForm.control}
          name="nombres"
          render={({ field }) => (
            <TextField
              theme="app"
              label="Nombres"
              value={field.value}
              onChangeText={field.onChange}
              onBlur={field.onBlur}
              error={profileForm.formState.errors.nombres?.message}
            />
          )}
        />
        <Controller
          control={profileForm.control}
          name="apellidos"
          render={({ field }) => (
            <TextField
              theme="app"
              label="Apellidos"
              value={field.value}
              onChangeText={field.onChange}
              onBlur={field.onBlur}
              error={profileForm.formState.errors.apellidos?.message}
            />
          )}
        />
        <Controller
          control={profileForm.control}
          name="carrera"
          render={({ field }) => (
            <TextField
              theme="app"
              label="Carrera"
              value={field.value}
              onChangeText={field.onChange}
              onBlur={field.onBlur}
            />
          )}
        />
        <Controller
          control={profileForm.control}
          name="ciclo_o_semestre"
          render={({ field }) => (
            <TextField
              theme="app"
              label="Ciclo / semestre"
              value={field.value}
              onChangeText={field.onChange}
              onBlur={field.onBlur}
            />
          )}
        />

        {profileError ? (
          <Text variant="body" style={{ color: colors.danger, marginBottom: spacing[3] }}>
            {profileError}
          </Text>
        ) : null}
        {profileSaved ? (
          <Text variant="body" style={{ color: colors.success, marginBottom: spacing[3] }}>
            Perfil actualizado.
          </Text>
        ) : null}
        <Button
          theme="app"
          title="Guardar cambios"
          onPress={profileForm.handleSubmit(onSaveProfile)}
          loading={profileForm.formState.isSubmitting}
        />
      </View>

      <Text variant="h2" style={[styles.appText, { marginTop: spacing[6] }]}>
        Cambiar contraseña
      </Text>
      <View style={styles.card}>
        <Controller
          control={passwordForm.control}
          name="password_actual"
          render={({ field }) => (
            <TextField
              theme="app"
              label="Contraseña actual"
              value={field.value}
              onChangeText={field.onChange}
              onBlur={field.onBlur}
              error={passwordForm.formState.errors.password_actual?.message}
              secureTextEntry
            />
          )}
        />
        <Controller
          control={passwordForm.control}
          name="password_nueva"
          render={({ field }) => (
            <TextField
              theme="app"
              label="Contraseña nueva"
              value={field.value}
              onChangeText={field.onChange}
              onBlur={field.onBlur}
              error={passwordForm.formState.errors.password_nueva?.message}
              secureTextEntry
            />
          )}
        />

        {passwordError ? (
          <Text variant="body" style={{ color: colors.danger, marginBottom: spacing[3] }}>
            {passwordError}
          </Text>
        ) : null}
        {passwordSaved ? (
          <Text variant="body" style={{ color: colors.success, marginBottom: spacing[3] }}>
            Contraseña actualizada.
          </Text>
        ) : null}
        <Button
          theme="app"
          title="Cambiar contraseña"
          onPress={passwordForm.handleSubmit(onChangePassword)}
          loading={passwordForm.formState.isSubmitting}
        />
      </View>
    </ScrollView>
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
  card: {
    marginTop: spacing[4],
    backgroundColor: colors.appSurface,
    borderRadius: radius.lg,
    borderWidth: 1,
    borderColor: colors.appBorder,
    padding: spacing[4],
  },
});
