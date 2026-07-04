import { useRouter } from 'expo-router';
import { CalendarClock, CreditCard, MapPin, ShieldCheck } from 'lucide-react-native';
import { Pressable, StyleSheet, View } from 'react-native';

import { Text } from '../ui/Text';
import { colors, radius, spacing } from '../../theme/tokens';
import type { EventPublic } from '../../types/event';

const CATEGORIA_LABEL: Record<string, string> = {
  conferencia: 'Conferencia',
  seminario: 'Seminario',
  taller: 'Taller',
  hackathon: 'Hackathon',
  reunion_rama_estudiantil: 'Reunión de rama',
  evento_interuniversitario: 'Interuniversitario',
  otro: 'Evento',
};

function formatFecha(iso: string): string {
  const date = new Date(iso);
  return date.toLocaleDateString('es-PE', { day: '2-digit', month: 'short' }) +
    ' · ' +
    date.toLocaleTimeString('es-PE', { hour: '2-digit', minute: '2-digit' });
}

export function EventCard({ event }: { event: EventPublic }) {
  const router = useRouter();
  const sinCupo = event.cupo_maximo !== null && event.inscritos_actuales >= event.cupo_maximo;

  return (
    <Pressable
      onPress={() => router.push(`/(student)/event/${event.id}`)}
      style={styles.card}
    >
      <View style={styles.badgesRow}>
        <View style={styles.categoriaBadge}>
          <Text variant="caption" style={styles.categoriaText}>
            {(CATEGORIA_LABEL[event.categoria] ?? event.categoria).toUpperCase()}
          </Text>
        </View>
        {event.es_pagado ? (
          <View style={[styles.iconBadge, { backgroundColor: colors.heroBg }]}>
            <CreditCard size={12} color="#FFFFFF" />
          </View>
        ) : null}
        {event.requiere_verificacion_documento ? (
          <View style={[styles.iconBadge, { backgroundColor: colors.info }]}>
            <ShieldCheck size={12} color="#FFFFFF" />
          </View>
        ) : null}
        {sinCupo ? (
          <View style={[styles.iconBadge, { backgroundColor: colors.warning }]}>
            <Text variant="caption" style={{ color: '#FFFFFF' }}>
              LLENO
            </Text>
          </View>
        ) : null}
      </View>

      <Text variant="h2" style={styles.titulo}>
        {event.titulo}
      </Text>

      <View style={styles.metaRow}>
        <CalendarClock size={16} color={colors.appTextSecondary} />
        <Text variant="caption" style={styles.metaText}>
          {formatFecha(event.fecha_hora_inicio)}
        </Text>
      </View>
      {event.ubicacion.ciudad ? (
        <View style={styles.metaRow}>
          <MapPin size={16} color={colors.appTextSecondary} />
          <Text variant="caption" style={styles.metaText}>
            {event.ubicacion.ciudad}
          </Text>
        </View>
      ) : null}
    </Pressable>
  );
}

const styles = StyleSheet.create({
  card: {
    backgroundColor: colors.appSurface,
    borderRadius: radius.lg,
    borderWidth: 1,
    borderColor: colors.appBorder,
    padding: spacing[4],
    marginBottom: spacing[3],
  },
  badgesRow: {
    flexDirection: 'row',
    gap: spacing[2],
    marginBottom: spacing[2],
  },
  categoriaBadge: {
    backgroundColor: colors.accent100,
    borderRadius: radius.sm,
    paddingHorizontal: spacing[2],
    paddingVertical: 2,
  },
  categoriaText: {
    color: colors.accent600,
  },
  iconBadge: {
    borderRadius: radius.sm,
    paddingHorizontal: spacing[2],
    paddingVertical: 2,
    alignItems: 'center',
    justifyContent: 'center',
  },
  titulo: {
    color: colors.appTextPrimary,
    marginBottom: spacing[2],
  },
  metaRow: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: spacing[2],
    marginTop: spacing[1],
  },
  metaText: {
    color: colors.appTextSecondary,
  },
});
