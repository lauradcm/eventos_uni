import { useCallback, useEffect, useState } from 'react';
import { Controller, useForm } from 'react-hook-form';
import { ScrollView, StyleSheet, View } from 'react-native';
import { z } from 'zod';

import { InstitutionHeader } from '../../components/navigation/InstitutionHeader';
import { Button } from '../../components/ui/Button';
import { Text } from '../../components/ui/Text';
import { TextField } from '../../components/ui/TextField';
import { ApiError, getMyInstitution, updateMyInstitution } from '../../services/api';
import { useAuthStore } from '../../store/authStore';
import { colors, radius, spacing } from '../../theme/tokens';
import { zodResolver } from '../../utils/zodResolver';

const schema = z.object({
  dominios: z.string().min(1, 'Ingresa al menos un dominio de correo.'),
  descripcion: z.string().optional(),
  logo_url: z.string().optional(),
});

type FormValues = z.infer<typeof schema>;

export default function InstitutionSettingsScreen() {
  const accessToken = useAuthStore((state) => state.accessToken);
  const [loadError, setLoadError] = useState<string | null>(null);
  const [saveError, setSaveError] = useState<string | null>(null);
  const [saved, setSaved] = useState(false);
  const [nombre, setNombre] = useState('');
  const [estadoAprobacion, setEstadoAprobacion] = useState('');
  const {
    control,
    handleSubmit,
    reset,
    formState: { errors, isSubmitting },
  } = useForm<FormValues>({
    resolver: zodResolver(schema),
    defaultValues: { dominios: '', descripcion: '', logo_url: '' },
  });

  const load = useCallback(async () => {
    if (!accessToken) return;
    try {
      const institution = await getMyInstitution(accessToken);
      setNombre(institution.nombre);
      setEstadoAprobacion(institution.estado_aprobacion);
      reset({
        dominios: institution.dominios_correo.join(', '),
        descripcion: institution.descripcion ?? '',
        logo_url: institution.logo_url ?? '',
      });
    } catch (err) {
      setLoadError(err instanceof ApiError ? err.message : 'No se pudo cargar la institución.');
    }
  }, [accessToken, reset]);

  useEffect(() => {
    load();
  }, [load]);

  const onSubmit = async (values: FormValues) => {
    if (!accessToken) return;
    setSaveError(null);
    setSaved(false);
    const dominios_correo = values.dominios
      .split(',')
      .map((d) => d.trim())
      .filter((d) => d.length > 0);

    try {
      await updateMyInstitution(
        {
          dominios_correo,
          descripcion: values.descripcion || null,
          logo_url: values.logo_url || null,
        },
        accessToken
      );
      setSaved(true);
    } catch (err) {
      setSaveError(err instanceof ApiError ? err.message : 'No se pudo guardar.');
    }
  };

  return (
    <View style={styles.flex}>
    <InstitutionHeader title="Configuración" />
    <ScrollView style={styles.flex} contentContainerStyle={styles.container}>
      <Text variant="h1" style={styles.appText}>
        {nombre || 'Configuración de institución'}
      </Text>
      <Text variant="caption" style={[styles.appTextSecondary, styles.statusBadge]}>
        estado_aprobacion: {estadoAprobacion}
      </Text>

      {loadError ? (
        <Text variant="body" style={{ color: colors.danger, marginTop: spacing[4] }}>
          {loadError}
        </Text>
      ) : null}

      <View style={styles.card}>
        <Controller
          control={control}
          name="dominios"
          render={({ field }) => (
            <TextField
              theme="app"
              label="Dominios de correo (separados por coma)"
              value={field.value}
              onChangeText={field.onChange}
              onBlur={field.onBlur}
              error={errors.dominios?.message}
              autoCapitalize="none"
            />
          )}
        />
        <Controller
          control={control}
          name="descripcion"
          render={({ field }) => (
            <TextField
              theme="app"
              label="Descripción"
              value={field.value}
              onChangeText={field.onChange}
              onBlur={field.onBlur}
              error={errors.descripcion?.message}
              multiline
            />
          )}
        />
        <Controller
          control={control}
          name="logo_url"
          render={({ field }) => (
            <TextField
              theme="app"
              label="URL del logo"
              value={field.value}
              onChangeText={field.onChange}
              onBlur={field.onBlur}
              error={errors.logo_url?.message}
              autoCapitalize="none"
              placeholder="https://..."
            />
          )}
        />

        {saveError ? (
          <Text variant="body" style={{ color: colors.danger, marginBottom: spacing[3] }}>
            {saveError}
          </Text>
        ) : null}
        {saved ? (
          <Text variant="body" style={{ color: colors.success, marginBottom: spacing[3] }}>
            Cambios guardados.
          </Text>
        ) : null}

        <Button
          theme="app"
          title="Guardar cambios"
          onPress={handleSubmit(onSubmit)}
          loading={isSubmitting}
        />
      </View>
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
  statusBadge: {
    marginTop: spacing[2],
  },
  card: {
    marginTop: spacing[5],
    backgroundColor: colors.appSurface,
    borderRadius: radius.lg,
    borderWidth: 1,
    borderColor: colors.appBorder,
    padding: spacing[4],
  },
});
