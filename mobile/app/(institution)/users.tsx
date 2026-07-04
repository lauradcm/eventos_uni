import { Plus, UserX } from 'lucide-react-native';
import { useCallback, useEffect, useState } from 'react';
import { Controller, useForm } from 'react-hook-form';
import { Pressable, ScrollView, StyleSheet, View } from 'react-native';
import { z } from 'zod';

import { InstitutionHeader } from '../../components/navigation/InstitutionHeader';
import { Button } from '../../components/ui/Button';
import { ReportButton } from '../../components/ui/ReportButton';
import { Text } from '../../components/ui/Text';
import { TextField } from '../../components/ui/TextField';
import { ApiError, createUser, listUsers, suspendUser } from '../../services/api';
import { useAuthStore } from '../../store/authStore';
import { colors, radius, spacing } from '../../theme/tokens';
import type { UserPublic } from '../../types/auth';
import { zodResolver } from '../../utils/zodResolver';

const schema = z.object({
  nombres: z.string().min(1, 'Ingresa los nombres.'),
  apellidos: z.string().min(1, 'Ingresa los apellidos.'),
  correo: z.string().email('Correo inválido.'),
  password: z.string().min(8, 'Mínimo 8 caracteres.'),
  rol: z.enum(['estudiante', 'docente']),
});

type FormValues = z.infer<typeof schema>;

const ROL_FILTERS: { value: string; label: string }[] = [
  { value: '', label: 'Todos' },
  { value: 'estudiante', label: 'Estudiantes' },
  { value: 'docente', label: 'Docentes' },
];

function UserRow({ user, onSuspended }: { user: UserPublic; onSuspended: () => void }) {
  const accessToken = useAuthStore((state) => state.accessToken);
  const [error, setError] = useState<string | null>(null);
  const isActivo = user.estado_cuenta === 'activo';

  const onSuspend = async () => {
    if (!accessToken) return;
    try {
      await suspendUser(user.id, accessToken);
      onSuspended();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'No se pudo suspender.');
    }
  };

  return (
    <View style={styles.userCard}>
      <View style={styles.userHeader}>
        <View>
          <Text variant="bodyStrong" style={styles.appText}>
            {user.nombres} {user.apellidos}
          </Text>
          <Text variant="caption" style={styles.appTextSecondary}>
            {user.correo} · {user.rol} · {user.estado_cuenta}
          </Text>
          <Text variant="caption" style={styles.appTextSecondary}>
            documento_verificado: {user.documento_verificado}
          </Text>
        </View>
        {isActivo ? (
          <Pressable onPress={onSuspend} style={styles.iconButton}>
            <UserX size={20} color={colors.danger} />
          </Pressable>
        ) : null}
      </View>
      {error ? (
        <Text variant="caption" style={{ color: colors.danger }}>
          {error}
        </Text>
      ) : null}
      <View style={{ marginTop: spacing[2] }}>
        <ReportButton tipoEntidad="usuario" entidadId={user.id} />
      </View>
    </View>
  );
}

export default function InstitutionUsersScreen() {
  const accessToken = useAuthStore((state) => state.accessToken);
  const [users, setUsers] = useState<UserPublic[]>([]);
  const [rolFilter, setRolFilter] = useState('');
  const [query, setQuery] = useState('');
  const [loadError, setLoadError] = useState<string | null>(null);
  const [showForm, setShowForm] = useState(false);
  const [formError, setFormError] = useState<string | null>(null);
  const {
    control,
    handleSubmit,
    reset,
    formState: { errors, isSubmitting },
  } = useForm<FormValues>({
    resolver: zodResolver(schema),
    defaultValues: { nombres: '', apellidos: '', correo: '', password: '', rol: 'estudiante' },
  });

  const load = useCallback(async () => {
    if (!accessToken) return;
    try {
      const data = await listUsers(
        { rol: (rolFilter || undefined) as 'estudiante' | 'docente' | undefined, q: query || undefined },
        accessToken
      );
      setUsers(data);
    } catch (err) {
      setLoadError(err instanceof ApiError ? err.message : 'No se pudo cargar la lista.');
    }
  }, [accessToken, rolFilter, query]);

  useEffect(() => {
    load();
  }, [load]);

  const onSubmit = async (values: FormValues) => {
    if (!accessToken) return;
    setFormError(null);
    try {
      await createUser(values, accessToken);
      reset();
      setShowForm(false);
      await load();
    } catch (err) {
      setFormError(err instanceof ApiError ? err.message : 'No se pudo crear el usuario.');
    }
  };

  return (
    <View style={styles.flex}>
    <InstitutionHeader title="Usuarios" />
    <ScrollView style={styles.flex} contentContainerStyle={styles.container}>
      <View style={styles.headerRow}>
        <Text variant="h1" style={styles.appText}>
          Alta manual y filtros
        </Text>
        <Pressable onPress={() => setShowForm((v) => !v)} style={styles.fab}>
          <Plus size={20} color="#FFFFFF" />
        </Pressable>
      </View>

      <TextField
        theme="app"
        label="Buscar por nombre o correo"
        value={query}
        onChangeText={setQuery}
        autoCapitalize="none"
      />

      <View style={styles.chipsRow}>
        {ROL_FILTERS.map((option) => (
          <Pressable
            key={option.value}
            onPress={() => setRolFilter(option.value)}
            style={[styles.chip, rolFilter === option.value ? styles.chipActive : null]}
          >
            <Text
              variant="caption"
              style={rolFilter === option.value ? styles.chipTextActive : styles.chipText}
            >
              {option.label}
            </Text>
          </Pressable>
        ))}
      </View>

      {loadError ? (
        <Text variant="body" style={{ color: colors.danger, marginTop: spacing[3] }}>
          {loadError}
        </Text>
      ) : null}

      {showForm ? (
        <View style={styles.formCard}>
          <Controller
            control={control}
            name="nombres"
            render={({ field }) => (
              <TextField
                theme="app"
                label="Nombres"
                value={field.value}
                onChangeText={field.onChange}
                onBlur={field.onBlur}
                error={errors.nombres?.message}
              />
            )}
          />
          <Controller
            control={control}
            name="apellidos"
            render={({ field }) => (
              <TextField
                theme="app"
                label="Apellidos"
                value={field.value}
                onChangeText={field.onChange}
                onBlur={field.onBlur}
                error={errors.apellidos?.message}
              />
            )}
          />
          <Controller
            control={control}
            name="correo"
            render={({ field }) => (
              <TextField
                theme="app"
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
                theme="app"
                label="Contraseña inicial"
                value={field.value}
                onChangeText={field.onChange}
                onBlur={field.onBlur}
                error={errors.password?.message}
                secureTextEntry
              />
            )}
          />
          <Controller
            control={control}
            name="rol"
            render={({ field }) => (
              <View style={styles.chipsRow}>
                {(['estudiante', 'docente'] as const).map((rol) => (
                  <Pressable
                    key={rol}
                    onPress={() => field.onChange(rol)}
                    style={[styles.chip, field.value === rol ? styles.chipActive : null]}
                  >
                    <Text
                      variant="caption"
                      style={field.value === rol ? styles.chipTextActive : styles.chipText}
                    >
                      {rol}
                    </Text>
                  </Pressable>
                ))}
              </View>
            )}
          />
          {formError ? (
            <Text variant="body" style={{ color: colors.danger, marginVertical: spacing[3] }}>
              {formError}
            </Text>
          ) : null}
          <Button
            theme="app"
            title="Dar de alta"
            onPress={handleSubmit(onSubmit)}
            loading={isSubmitting}
          />
        </View>
      ) : null}

      {users.map((user) => (
        <UserRow key={user.id} user={user} onSuspended={load} />
      ))}
      {users.length === 0 && !showForm ? (
        <Text variant="body" style={[styles.appTextSecondary, { marginTop: spacing[4] }]}>
          No hay usuarios que coincidan con el filtro.
        </Text>
      ) : null}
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
  headerRow: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    marginBottom: spacing[4],
  },
  fab: {
    width: 44,
    height: 44,
    borderRadius: radius.pill,
    backgroundColor: colors.accent500,
    alignItems: 'center',
    justifyContent: 'center',
  },
  appText: {
    color: colors.appTextPrimary,
  },
  appTextSecondary: {
    color: colors.appTextSecondary,
  },
  chipsRow: {
    flexDirection: 'row',
    flexWrap: 'wrap',
    gap: spacing[2],
    marginBottom: spacing[4],
  },
  chip: {
    paddingVertical: spacing[1],
    paddingHorizontal: spacing[3],
    borderRadius: radius.pill,
    borderWidth: 1,
    borderColor: colors.appBorder,
  },
  chipActive: {
    backgroundColor: colors.accent500,
    borderColor: colors.accent500,
  },
  chipText: {
    color: colors.appTextSecondary,
  },
  chipTextActive: {
    color: '#FFFFFF',
  },
  formCard: {
    backgroundColor: colors.appSurface,
    borderRadius: radius.lg,
    borderWidth: 1,
    borderColor: colors.appBorder,
    padding: spacing[4],
    marginBottom: spacing[5],
  },
  userCard: {
    backgroundColor: colors.appSurface,
    borderRadius: radius.lg,
    borderWidth: 1,
    borderColor: colors.appBorder,
    padding: spacing[4],
    marginBottom: spacing[3],
  },
  userHeader: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'flex-start',
  },
  iconButton: {
    padding: spacing[2],
  },
});
