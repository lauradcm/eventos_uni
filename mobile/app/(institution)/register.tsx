import { useRouter } from 'expo-router';
import { useState } from 'react';
import { Controller, useForm } from 'react-hook-form';
import { KeyboardAvoidingView, Platform, Pressable, ScrollView, StyleSheet, View } from 'react-native';
import { z } from 'zod';

import { Button } from '../../components/ui/Button';
import { Text } from '../../components/ui/Text';
import { TextField } from '../../components/ui/TextField';
import { ApiError, registerInstitution } from '../../services/api';
import { colors, radius, spacing } from '../../theme/tokens';
import type { TipoInstitucion } from '../../types/institution';
import { zodResolver } from '../../utils/zodResolver';

const TIPO_OPTIONS: { value: TipoInstitucion; label: string }[] = [
  { value: 'universidad', label: 'Universidad' },
  { value: 'instituto', label: 'Instituto' },
  { value: 'empresa', label: 'Empresa' },
  { value: 'organizacion_estudiantil', label: 'Organización estudiantil' },
  { value: 'otro', label: 'Otro' },
];

const schema = z.object({
  nombre: z.string().min(1, 'Ingresa el nombre de la institución.'),
  tipo_institucion: z.enum([
    'universidad',
    'instituto',
    'empresa',
    'organizacion_estudiantil',
    'otro',
  ]),
  identificador_legal: z.string().min(1, 'Ingresa el RUC u otro identificador legal.'),
  ciudad: z.string().min(1, 'Ingresa la ciudad.'),
  pais: z.string().min(1, 'Ingresa el país.'),
  dominios: z.string().min(1, 'Ingresa al menos un dominio de correo.'),
  admin_nombres: z.string().min(1, 'Ingresa tus nombres.'),
  admin_apellidos: z.string().min(1, 'Ingresa tus apellidos.'),
  admin_correo: z.string().email('Correo inválido.'),
  admin_password: z.string().min(8, 'Mínimo 8 caracteres.'),
});

type FormValues = z.infer<typeof schema>;

export default function RegisterInstitutionScreen() {
  const router = useRouter();
  const [formError, setFormError] = useState<string | null>(null);
  const {
    control,
    handleSubmit,
    watch,
    setValue,
    formState: { errors, isSubmitting },
  } = useForm<FormValues>({
    resolver: zodResolver(schema),
    defaultValues: {
      nombre: '',
      tipo_institucion: 'universidad',
      identificador_legal: '',
      ciudad: '',
      pais: 'Perú',
      dominios: '',
      admin_nombres: '',
      admin_apellidos: '',
      admin_correo: '',
      admin_password: '',
    },
  });
  const tipoSeleccionado = watch('tipo_institucion');

  const onSubmit = async (values: FormValues) => {
    setFormError(null);
    const dominios_correo = values.dominios
      .split(',')
      .map((d) => d.trim())
      .filter((d) => d.length > 0);

    try {
      await registerInstitution({
        nombre: values.nombre,
        tipo_institucion: values.tipo_institucion,
        identificador_legal: values.identificador_legal,
        ciudad: values.ciudad,
        pais: values.pais,
        dominios_correo,
        admin_nombres: values.admin_nombres,
        admin_apellidos: values.admin_apellidos,
        admin_correo: values.admin_correo,
        admin_password: values.admin_password,
      });
      router.replace({
        pathname: '/(auth)/login',
        params: { correo: values.admin_correo, registered: '1' },
      });
    } catch (err) {
      setFormError(
        err instanceof ApiError ? err.message : 'No se pudo registrar la institución.'
      );
    }
  };

  return (
    <KeyboardAvoidingView
      style={styles.flex}
      behavior={Platform.OS === 'ios' ? 'padding' : undefined}
    >
      <ScrollView contentContainerStyle={styles.container}>
        <Text variant="display" style={styles.title}>
          Registra tu institución
        </Text>
        <Text variant="body" style={styles.subtitle}>
          Queda pendiente de aprobación por el equipo de UniEventos antes de poder crear eventos.
        </Text>

        <Controller
          control={control}
          name="nombre"
          render={({ field }) => (
            <TextField
              label="Nombre de la institución"
              value={field.value}
              onChangeText={field.onChange}
              onBlur={field.onBlur}
              error={errors.nombre?.message}
            />
          )}
        />

        <Text variant="caption" style={styles.chipsLabel}>
          Tipo de institución
        </Text>
        <View style={styles.chipsRow}>
          {TIPO_OPTIONS.map((option) => (
            <Pressable
              key={option.value}
              onPress={() => setValue('tipo_institucion', option.value)}
              style={[styles.chip, tipoSeleccionado === option.value ? styles.chipActive : null]}
            >
              <Text
                variant="caption"
                style={
                  tipoSeleccionado === option.value ? styles.chipTextActive : styles.chipText
                }
              >
                {option.label}
              </Text>
            </Pressable>
          ))}
        </View>

        <Controller
          control={control}
          name="identificador_legal"
          render={({ field }) => (
            <TextField
              label="RUC / identificador legal"
              value={field.value}
              onChangeText={field.onChange}
              onBlur={field.onBlur}
              error={errors.identificador_legal?.message}
            />
          )}
        />
        <Controller
          control={control}
          name="ciudad"
          render={({ field }) => (
            <TextField
              label="Ciudad"
              value={field.value}
              onChangeText={field.onChange}
              onBlur={field.onBlur}
              error={errors.ciudad?.message}
            />
          )}
        />
        <Controller
          control={control}
          name="pais"
          render={({ field }) => (
            <TextField
              label="País"
              value={field.value}
              onChangeText={field.onChange}
              onBlur={field.onBlur}
              error={errors.pais?.message}
            />
          )}
        />
        <Controller
          control={control}
          name="dominios"
          render={({ field }) => (
            <TextField
              label="Dominios de correo institucional (separados por coma)"
              value={field.value}
              onChangeText={field.onChange}
              onBlur={field.onBlur}
              error={errors.dominios?.message}
              autoCapitalize="none"
              placeholder="urp.edu.pe, alumno.urp.edu.pe"
            />
          )}
        />

        <Text variant="h2" style={styles.sectionTitle}>
          Cuenta de administrador
        </Text>
        <Controller
          control={control}
          name="admin_nombres"
          render={({ field }) => (
            <TextField
              label="Nombres"
              value={field.value}
              onChangeText={field.onChange}
              onBlur={field.onBlur}
              error={errors.admin_nombres?.message}
              autoCapitalize="words"
            />
          )}
        />
        <Controller
          control={control}
          name="admin_apellidos"
          render={({ field }) => (
            <TextField
              label="Apellidos"
              value={field.value}
              onChangeText={field.onChange}
              onBlur={field.onBlur}
              error={errors.admin_apellidos?.message}
              autoCapitalize="words"
            />
          )}
        />
        <Controller
          control={control}
          name="admin_correo"
          render={({ field }) => (
            <TextField
              label="Correo"
              value={field.value}
              onChangeText={field.onChange}
              onBlur={field.onBlur}
              error={errors.admin_correo?.message}
              autoCapitalize="none"
              keyboardType="email-address"
            />
          )}
        />
        <Controller
          control={control}
          name="admin_password"
          render={({ field }) => (
            <TextField
              label="Contraseña"
              value={field.value}
              onChangeText={field.onChange}
              onBlur={field.onBlur}
              error={errors.admin_password?.message}
              secureTextEntry
            />
          )}
        />

        {formError ? (
          <Text variant="body" style={styles.formError}>
            {formError}
          </Text>
        ) : null}

        <Button
          title="Enviar solicitud"
          onPress={handleSubmit(onSubmit)}
          loading={isSubmitting}
        />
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
    paddingBottom: spacing[7],
  },
  title: {
    color: colors.heroTextPrimary,
  },
  subtitle: {
    color: colors.heroTextSecondary,
    marginTop: spacing[2],
    marginBottom: spacing[6],
  },
  sectionTitle: {
    color: colors.heroTextPrimary,
    marginTop: spacing[2],
    marginBottom: spacing[3],
  },
  chipsLabel: {
    color: colors.heroTextSecondary,
    marginBottom: spacing[2],
  },
  chipsRow: {
    flexDirection: 'row',
    flexWrap: 'wrap',
    gap: spacing[2],
    marginBottom: spacing[4],
  },
  chip: {
    paddingVertical: spacing[2],
    paddingHorizontal: spacing[4],
    borderRadius: radius.pill,
    borderWidth: 1,
    borderColor: colors.heroDivider,
  },
  chipActive: {
    backgroundColor: colors.accent500,
    borderColor: colors.accent500,
  },
  chipText: {
    color: colors.heroTextSecondary,
  },
  chipTextActive: {
    color: '#FFFFFF',
  },
  formError: {
    color: colors.danger,
    marginBottom: spacing[4],
  },
});
