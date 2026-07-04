import { useQuery } from '@tanstack/react-query';
import { useRouter } from 'expo-router';
import { Plus } from 'lucide-react-native';
import { useState } from 'react';
import { Pressable, ScrollView, StyleSheet, View } from 'react-native';

import { InstitutionHeader } from '../../components/navigation/InstitutionHeader';
import { Text } from '../../components/ui/Text';
import { getAgenda } from '../../services/api';
import { useAuthStore } from '../../store/authStore';
import { colors, radius, spacing } from '../../theme/tokens';
import type { EstadoEvento } from '../../types/event';

const TABS: { value: EstadoEvento | undefined; label: string }[] = [
  { value: undefined, label: 'Todos' },
  { value: 'borrador', label: 'Borrador' },
  { value: 'publicado', label: 'Publicado' },
  { value: 'en_curso', label: 'En curso' },
  { value: 'finalizado', label: 'Finalizado' },
  { value: 'cancelado', label: 'Cancelado' },
];

export default function DashboardScreen() {
  const router = useRouter();
  const accessToken = useAuthStore((state) => state.accessToken);
  const [tab, setTab] = useState<EstadoEvento | undefined>(undefined);

  const { data, isLoading } = useQuery({
    queryKey: ['events', 'agenda', tab],
    queryFn: () => getAgenda(tab, accessToken!),
    enabled: !!accessToken,
  });

  const events = data ?? [];

  return (
    <View style={styles.flex}>
      <InstitutionHeader title="Agenda institucional" />
      <ScrollView style={styles.flex} contentContainerStyle={styles.container}>
        <ScrollView horizontal showsHorizontalScrollIndicator={false}>
          <View style={styles.tabsRow}>
            {TABS.map((option) => {
              const active = tab === option.value;
              return (
                <Pressable
                  key={option.label}
                  onPress={() => setTab(option.value)}
                  style={styles.tab}
                >
                  <Text
                    variant="body"
                    style={active ? styles.tabActiveText : styles.tabText}
                  >
                    {option.label}
                  </Text>
                  {active ? <View style={styles.tabUnderline} /> : null}
                </Pressable>
              );
            })}
          </View>
        </ScrollView>

        {isLoading ? (
          <Text variant="body" style={styles.appTextSecondary}>
            Cargando...
          </Text>
        ) : null}
        {!isLoading && events.length === 0 ? (
          <Text variant="body" style={[styles.appTextSecondary, { marginTop: spacing[5] }]}>
            No hay eventos en este filtro.
          </Text>
        ) : null}

        {events.map((event) => (
          <Pressable
            key={event.id}
            style={styles.card}
            onPress={() => router.push(`/(institution)/events/${event.id}`)}
          >
            <Text variant="h2" style={styles.appText}>
              {event.titulo}
            </Text>
            <Text variant="caption" style={styles.appTextSecondary}>
              {event.estado} · {new Date(event.fecha_hora_inicio).toLocaleDateString('es-PE')} ·{' '}
              {event.inscritos_actuales}
              {event.cupo_maximo !== null ? `/${event.cupo_maximo}` : ''} inscritos
            </Text>
          </Pressable>
        ))}
      </ScrollView>

      <Pressable
        onPress={() => router.push('/(institution)/events/create')}
        style={styles.fab}
      >
        <Plus size={24} color="#FFFFFF" />
      </Pressable>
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
    paddingBottom: spacing[7],
  },
  fab: {
    position: 'absolute',
    right: spacing[5],
    bottom: spacing[6],
    width: 56,
    height: 56,
    borderRadius: radius.pill,
    backgroundColor: colors.accent500,
    alignItems: 'center',
    justifyContent: 'center',
    shadowColor: '#000',
    shadowOpacity: 0.2,
    shadowOffset: { width: 0, height: 4 },
    shadowRadius: 8,
    elevation: 6,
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
    marginBottom: spacing[4],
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
});
