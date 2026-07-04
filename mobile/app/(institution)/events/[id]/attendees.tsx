import { useQuery, useQueryClient } from '@tanstack/react-query';
import { useLocalSearchParams } from 'expo-router';
import { Check, X } from 'lucide-react-native';
import { useState } from 'react';
import { Pressable, ScrollView, StyleSheet, View } from 'react-native';

import { Text } from '../../../../components/ui/Text';
import { ApiError, listAttendees, markAttendance } from '../../../../services/api';
import { useAuthStore } from '../../../../store/authStore';
import { colors, radius, spacing } from '../../../../theme/tokens';
import type { AttendeeTab } from '../../../../types/attendance';

const TABS: { value: AttendeeTab; label: string }[] = [
  { value: 'todos', label: 'Todos' },
  { value: 'asistio', label: 'Asistieron' },
  { value: 'no_asistio', label: 'No asistieron' },
  { value: 'en_espera', label: 'En espera' },
];

export default function AttendeesScreen() {
  const { id } = useLocalSearchParams<{ id: string }>();
  const queryClient = useQueryClient();
  const accessToken = useAuthStore((state) => state.accessToken);
  const [tab, setTab] = useState<AttendeeTab>('todos');
  const [error, setError] = useState<string | null>(null);

  const attendeesQuery = useQuery({
    queryKey: ['attendees', id, tab],
    queryFn: () => listAttendees(id!, tab, accessToken!),
    enabled: !!accessToken && !!id,
  });

  const onMark = async (registrationId: string, asistio: boolean) => {
    if (!accessToken) return;
    setError(null);
    try {
      await markAttendance(registrationId, { asistio }, accessToken);
      queryClient.invalidateQueries({ queryKey: ['attendees', id] });
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'No se pudo marcar la asistencia.');
    }
  };

  const attendees = attendeesQuery.data ?? [];

  return (
    <ScrollView style={styles.flex} contentContainerStyle={styles.container}>
      <Text variant="h1" style={styles.appText}>
        Asistentes
      </Text>

      <View style={styles.tabsRow}>
        {TABS.map((option) => {
          const active = tab === option.value;
          return (
            <Pressable key={option.value} onPress={() => setTab(option.value)} style={styles.tab}>
              <Text variant="body" style={active ? styles.tabActiveText : styles.tabText}>
                {option.label}
              </Text>
              {active ? <View style={styles.tabUnderline} /> : null}
            </Pressable>
          );
        })}
      </View>

      {error ? (
        <Text variant="body" style={{ color: colors.danger, marginBottom: spacing[3] }}>
          {error}
        </Text>
      ) : null}

      {attendees.length === 0 ? (
        <Text variant="body" style={styles.appTextSecondary}>
          No hay inscritos en este filtro.
        </Text>
      ) : null}

      {attendees.map((attendee) => (
        <View key={attendee.registration_id} style={styles.card}>
          <View style={styles.rowBetween}>
            <View>
              <Text variant="bodyStrong" style={styles.appText}>
                {attendee.nombres} {attendee.apellidos}
              </Text>
              <Text variant="caption" style={styles.appTextSecondary}>
                {attendee.correo} · {attendee.estado_inscripcion} · {attendee.estado_asistencia}
                {attendee.metodo_validacion ? ` (${attendee.metodo_validacion})` : ''}
              </Text>
            </View>
            <View style={styles.actionsRow}>
              <Pressable
                onPress={() => onMark(attendee.registration_id, true)}
                style={[styles.iconButton, styles.approveButton]}
              >
                <Check size={16} color="#FFFFFF" />
              </Pressable>
              <Pressable
                onPress={() => onMark(attendee.registration_id, false)}
                style={[styles.iconButton, styles.rejectButton]}
              >
                <X size={16} color={colors.danger} />
              </Pressable>
            </View>
          </View>
        </View>
      ))}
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
  appTextSecondary: {
    color: colors.appTextSecondary,
  },
  tabsRow: {
    flexDirection: 'row',
    gap: spacing[4],
    marginVertical: spacing[4],
  },
  tab: {
    paddingBottom: spacing[2],
  },
  tabText: {
    color: colors.appTextSecondary,
  },
  tabActiveText: {
    color: colors.appTextPrimary,
  },
  tabUnderline: {
    height: 2,
    backgroundColor: colors.accent500,
    marginTop: spacing[1],
    borderRadius: 1,
  },
  card: {
    backgroundColor: colors.appSurface,
    borderRadius: radius.lg,
    borderWidth: 1,
    borderColor: colors.appBorder,
    padding: spacing[4],
    marginBottom: spacing[3],
  },
  rowBetween: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
  },
  actionsRow: {
    flexDirection: 'row',
    gap: spacing[2],
  },
  iconButton: {
    width: 32,
    height: 32,
    borderRadius: radius.pill,
    alignItems: 'center',
    justifyContent: 'center',
  },
  approveButton: {
    backgroundColor: colors.success,
  },
  rejectButton: {
    borderWidth: 1,
    borderColor: colors.danger,
  },
});
