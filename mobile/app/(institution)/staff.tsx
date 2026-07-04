import { Plus, UserX, UserCheck } from 'lucide-react-native';
import { useCallback, useEffect, useState } from 'react';
import { Controller, useForm } from 'react-hook-form';
import { Pressable, ScrollView, StyleSheet, View } from 'react-native';
import { z } from 'zod';

import { InstitutionHeader } from '../../components/navigation/InstitutionHeader';
import { Button } from '../../components/ui/Button';
import { Text } from '../../components/ui/Text';
import { TextField } from '../../components/ui/TextField';
import { ApiError, createStaff, listMyStaff, updateStaff } from '../../services/api';
import { useAuthStore } from '../../store/authStore';
import { colors, radius, spacing } from '../../theme/tokens';
import type { PermisoStaff } from '../../types/institution';
import type { UserPublic } from '../../types/auth';
import { zodResolver } from '../../utils/zodResolver';

const ALL_PERMISOS: { value: PermisoStaff; label: string }[] = [
  { value: 'crear_eventos', label: 'Crear eventos' },
  { value: 'gestionar_asistencia', label: 'Gestionar asistencia' },
  { value: 'ver_reportes', label: 'Ver reportes' },
  { value: 'gestionar_usuarios', label: 'Gestionar usuarios' },
];

const schema = z.object({
  nombres: z.string().min(1, 'Ingresa los nombres.'),
  apellidos: z.string().min(1, 'Ingresa los apellidos.'),
  correo: z.string().email('Correo inválido.'),
  password: z.string().min(8, 'Mínimo 8 caracteres.'),
});

type FormValues = z.infer<typeof schema>;

function PermisoChips({
  selected,
  onToggle,
}: {
  selected: PermisoStaff[];
  onToggle: (permiso: PermisoStaff) => void;
}) {
  return (
    <View style={styles.chipsRow}>
      {ALL_PERMISOS.map((option) => {
        const active = selected.includes(option.value);
        return (
          <Pressable
            key={option.value}
            onPress={() => onToggle(option.value)}
            style={[styles.chip, active ? styles.chipActive : null]}
          >
            <Text variant="caption" style={active ? styles.chipTextActive : styles.chipText}>
              {option.label}
            </Text>
          </Pressable>
        );
      })}
    </View>
  );
}

function StaffRow({ staff, onChanged }: { staff: UserPublic; onChanged: () => void }) {
  const accessToken = useAuthStore((state) => state.accessToken);
  const [permisos, setPermisos] = useState<PermisoStaff[]>(staff.permisos as PermisoStaff[]);
  const [error, setError] = useState<string | null>(null);
  const isActivo = staff.estado_cuenta === 'activo';

  const togglePermiso = async (permiso: PermisoStaff) => {
    if (!accessToken) return;
    const next = permisos.includes(permiso)
      ? permisos.filter((p) => p !== permiso)
      : [...permisos, permiso];
    setPermisos(next);
    try {
      await updateStaff(staff.id, { permisos: next }, accessToken);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'No se pudo actualizar permisos.');
    }
  };

  const toggleActivo = async () => {
    if (!accessToken) return;
    try {
      await updateStaff(staff.id, { activo: !isActivo }, accessToken);
      onChanged();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'No se pudo actualizar el estado.');
    }
  };

  return (
    <View style={styles.staffCard}>
      <View style={styles.staffHeader}>
        <View>
          <Text variant="bodyStrong" style={styles.appText}>
            {staff.nombres} {staff.apellidos}
          </Text>
          <Text variant="caption" style={styles.appTextSecondary}>
            {staff.correo} · {isActivo ? 'activo' : 'suspendido'}
          </Text>
        </View>
        <Pressable onPress={toggleActivo} style={styles.iconButton}>
          {isActivo ? (
            <UserX size={20} color={colors.danger} />
          ) : (
            <UserCheck size={20} color={colors.success} />
          )}
        </Pressable>
      </View>
      <PermisoChips selected={permisos} onToggle={togglePermiso} />
      {error ? (
        <Text variant="caption" style={{ color: colors.danger }}>
          {error}
        </Text>
      ) : null}
    </View>
  );
}

export default function StaffScreen() {
  const accessToken = useAuthStore((state) => state.accessToken);
  const [staffList, setStaffList] = useState<UserPublic[]>([]);
  const [loadError, setLoadError] = useState<string | null>(null);
  const [showForm, setShowForm] = useState(false);
  const [formError, setFormError] = useState<string | null>(null);
  const [selectedPermisos, setSelectedPermisos] = useState<PermisoStaff[]>([]);
  const {
    control,
    handleSubmit,
    reset,
    formState: { errors, isSubmitting },
  } = useForm<FormValues>({
    resolver: zodResolver(schema),
    defaultValues: { nombres: '', apellidos: '', correo: '', password: '' },
  });

  const load = useCallback(async () => {
    if (!accessToken) return;
    try {
      const data = await listMyStaff(accessToken);
      setStaffList(data);
    } catch (err) {
      setLoadError(err instanceof ApiError ? err.message : 'No se pudo cargar el staff.');
    }
  }, [accessToken]);

  useEffect(() => {
    load();
  }, [load]);

  const togglePermiso = (permiso: PermisoStaff) => {
    setSelectedPermisos((prev) =>
      prev.includes(permiso) ? prev.filter((p) => p !== permiso) : [...prev, permiso]
    );
  };

  const onSubmit = async (values: FormValues) => {
    if (!accessToken) return;
    setFormError(null);
    try {
      await createStaff({ ...values, permisos: selectedPermisos }, accessToken);
      reset();
      setSelectedPermisos([]);
      setShowForm(false);
      await load();
    } catch (err) {
      setFormError(err instanceof ApiError ? err.message : 'No se pudo crear el staff.');
    }
  };

  return (
    <View style={styles.flex}>
    <InstitutionHeader title="Staff" />
    <ScrollView style={styles.flex} contentContainerStyle={styles.container}>
      <View style={styles.headerRow}>
        <Text variant="h1" style={styles.appText}>
          Alta y permisos
        </Text>
        <Pressable onPress={() => setShowForm((v) => !v)} style={styles.fab}>
          <Plus size={20} color="#FFFFFF" />
        </Pressable>
      </View>

      {loadError ? (
        <Text variant="body" style={{ color: colors.danger }}>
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
          <Text variant="caption" style={[styles.appTextSecondary, { marginBottom: spacing[2] }]}>
            Permisos
          </Text>
          <PermisoChips selected={selectedPermisos} onToggle={togglePermiso} />
          {formError ? (
            <Text variant="body" style={{ color: colors.danger, marginBottom: spacing[3] }}>
              {formError}
            </Text>
          ) : null}
          <Button
            theme="app"
            title="Crear cuenta de staff"
            onPress={handleSubmit(onSubmit)}
            loading={isSubmitting}
          />
        </View>
      ) : null}

      {staffList.map((staff) => (
        <StaffRow key={staff.id} staff={staff} onChanged={load} />
      ))}
      {staffList.length === 0 && !showForm ? (
        <Text variant="body" style={styles.appTextSecondary}>
          Todavía no hay staff registrado.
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
    marginBottom: spacing[5],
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
  formCard: {
    backgroundColor: colors.appSurface,
    borderRadius: radius.lg,
    borderWidth: 1,
    borderColor: colors.appBorder,
    padding: spacing[4],
    marginBottom: spacing[5],
  },
  staffCard: {
    backgroundColor: colors.appSurface,
    borderRadius: radius.lg,
    borderWidth: 1,
    borderColor: colors.appBorder,
    padding: spacing[4],
    marginBottom: spacing[3],
  },
  staffHeader: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    marginBottom: spacing[3],
  },
  iconButton: {
    padding: spacing[2],
  },
  chipsRow: {
    flexDirection: 'row',
    flexWrap: 'wrap',
    gap: spacing[2],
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
});
