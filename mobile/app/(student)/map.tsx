import { useQuery } from '@tanstack/react-query';
import { useRouter } from 'expo-router';
import { CalendarClock } from 'lucide-react-native';
import { useState } from 'react';
import { StyleSheet, View } from 'react-native';
import MapView, { Marker } from 'react-native-maps';

import { FloatingTabBar } from '../../components/navigation/FloatingTabBar';
import { Button } from '../../components/ui/Button';
import { Text } from '../../components/ui/Text';
import { listEventsMap } from '../../services/api';
import { useAuthStore } from '../../store/authStore';
import { colors, radius, spacing } from '../../theme/tokens';
import type { EventMapItem } from '../../types/event';

const LIMA_REGION = {
  latitude: -12.05,
  longitude: -77.03,
  latitudeDelta: 0.3,
  longitudeDelta: 0.3,
};

export default function MapScreen() {
  const router = useRouter();
  const accessToken = useAuthStore((state) => state.accessToken);
  const [selected, setSelected] = useState<EventMapItem | null>(null);

  const { data } = useQuery({
    queryKey: ['events', 'map'],
    queryFn: () => listEventsMap({}, accessToken!),
    enabled: !!accessToken,
  });

  const events = (data ?? []).filter((e) => e.ubicacion.coordenadas);

  return (
    <View style={styles.flex}>
      <MapView style={StyleSheet.absoluteFill} initialRegion={LIMA_REGION}>
        {events.map((event) => (
          <Marker
            key={event.id}
            coordinate={{
              latitude: event.ubicacion.coordenadas!.lat,
              longitude: event.ubicacion.coordenadas!.lng,
            }}
            pinColor={colors.accent500}
            onPress={() => setSelected(event)}
          />
        ))}
      </MapView>

      {selected ? (
        <View style={styles.sheet}>
          <Text variant="h2" style={styles.appText}>
            {selected.titulo}
          </Text>
          <View style={styles.metaRow}>
            <CalendarClock size={16} color={colors.appTextSecondary} />
            <Text variant="caption" style={styles.appTextSecondary}>
              {new Date(selected.fecha_hora_inicio).toLocaleString('es-PE')}
            </Text>
          </View>
          <Button
            theme="app"
            title="Ver detalle"
            onPress={() => router.push(`/(student)/event/${selected.id}`)}
            style={{ marginTop: spacing[3] }}
          />
        </View>
      ) : null}
      <FloatingTabBar />
    </View>
  );
}

const styles = StyleSheet.create({
  flex: {
    flex: 1,
    backgroundColor: colors.appBg,
  },
  appText: {
    color: colors.appTextPrimary,
  },
  appTextSecondary: {
    color: colors.appTextSecondary,
  },
  metaRow: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: spacing[2],
    marginTop: spacing[2],
  },
  sheet: {
    position: 'absolute',
    bottom: 0,
    left: 0,
    right: 0,
    backgroundColor: colors.appSurface,
    borderTopLeftRadius: radius.xl,
    borderTopRightRadius: radius.xl,
    padding: spacing[5],
    shadowColor: '#000',
    shadowOpacity: 0.1,
    shadowOffset: { width: 0, height: -4 },
    shadowRadius: 12,
    elevation: 8,
  },
});
