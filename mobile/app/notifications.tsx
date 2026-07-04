import { useQuery, useQueryClient } from '@tanstack/react-query';
import { useRouter } from 'expo-router';
import { ArrowLeft, Bell } from 'lucide-react-native';
import { Pressable, ScrollView, StyleSheet, View } from 'react-native';

import { Text } from '../components/ui/Text';
import { listMyNotifications, markAllNotificationsRead, markNotificationRead } from '../services/api';
import { useAuthStore } from '../store/authStore';
import { colors, radius, spacing } from '../theme/tokens';
import type { NotificationPublic } from '../types/notification';

function timeAgo(iso: string): string {
  const diffMs = Date.now() - new Date(iso).getTime();
  const minutes = Math.floor(diffMs / 60000);
  if (minutes < 1) return 'ahora mismo';
  if (minutes < 60) return `hace ${minutes} min`;
  const hours = Math.floor(minutes / 60);
  if (hours < 24) return `hace ${hours} h`;
  const days = Math.floor(hours / 24);
  return `hace ${days} d`;
}

function NotificationRow({
  item,
  onPress,
}: {
  item: NotificationPublic;
  onPress: (item: NotificationPublic) => void;
}) {
  return (
    <Pressable style={styles.card} onPress={() => onPress(item)}>
      <View style={styles.cardHeader}>
        {!item.leido ? <View style={styles.dot} /> : null}
        <Text variant="bodyStrong" style={styles.appText}>
          {item.titulo}
        </Text>
      </View>
      <Text variant="body" style={styles.appTextSecondary}>
        {item.mensaje}
      </Text>
      <Text variant="caption" style={[styles.appTextSecondary, { marginTop: spacing[2] }]}>
        {timeAgo(item.created_at)}
      </Text>
    </Pressable>
  );
}

export default function NotificationsScreen() {
  const router = useRouter();
  const queryClient = useQueryClient();
  const { accessToken, setHasUnreadNotifications } = useAuthStore();

  const { data } = useQuery({
    queryKey: ['notifications', 'me'],
    queryFn: () => listMyNotifications(accessToken!),
    enabled: !!accessToken,
  });

  const items = data?.items ?? [];

  const refresh = async () => {
    const result = await queryClient.fetchQuery({
      queryKey: ['notifications', 'me'],
      queryFn: () => listMyNotifications(accessToken!),
    });
    setHasUnreadNotifications(result.unread_count > 0);
    queryClient.setQueryData(['notifications', 'me'], result);
  };

  const onPressItem = async (item: NotificationPublic) => {
    if (!accessToken || item.leido) return;
    try {
      await markNotificationRead(item.id, accessToken);
      refresh();
    } catch {
      // best-effort: si falla, el usuario puede reintentar tocando de nuevo.
    }
  };

  const onMarkAllRead = async () => {
    if (!accessToken) return;
    try {
      await markAllNotificationsRead(accessToken);
      refresh();
    } catch {
      // best-effort.
    }
  };

  return (
    <View style={styles.flex}>
      <View style={styles.header}>
        <Pressable onPress={() => router.back()} hitSlop={8}>
          <ArrowLeft size={22} color={colors.appTextPrimary} />
        </Pressable>
        <Text variant="h2" style={styles.appText}>
          Notificaciones
        </Text>
        <Pressable onPress={onMarkAllRead} hitSlop={8}>
          <Text variant="caption" style={{ color: colors.accent500 }}>
            Marcar todas
          </Text>
        </Pressable>
      </View>

      <ScrollView contentContainerStyle={styles.container}>
        {items.length === 0 ? (
          <View style={styles.empty}>
            <Bell size={32} color={colors.appTextSecondary} />
            <Text variant="body" style={[styles.appTextSecondary, { marginTop: spacing[3] }]}>
              Todavía no tienes notificaciones.
            </Text>
          </View>
        ) : null}
        {items.map((item) => (
          <NotificationRow key={item.id} item={item} onPress={onPressItem} />
        ))}
      </ScrollView>
    </View>
  );
}

const styles = StyleSheet.create({
  flex: {
    flex: 1,
    backgroundColor: colors.appBg,
  },
  header: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
    paddingHorizontal: spacing[5],
    paddingTop: spacing[7],
    paddingBottom: spacing[4],
  },
  container: {
    padding: spacing[5],
    paddingTop: 0,
    paddingBottom: spacing[7],
  },
  appText: {
    color: colors.appTextPrimary,
  },
  appTextSecondary: {
    color: colors.appTextSecondary,
  },
  card: {
    backgroundColor: colors.appSurface,
    borderRadius: radius.lg,
    borderWidth: 1,
    borderColor: colors.appBorder,
    padding: spacing[4],
    marginBottom: spacing[3],
  },
  cardHeader: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: spacing[2],
    marginBottom: spacing[1],
  },
  dot: {
    width: 8,
    height: 8,
    borderRadius: 4,
    backgroundColor: colors.danger,
  },
  empty: {
    alignItems: 'center',
    marginTop: spacing[7],
  },
});
