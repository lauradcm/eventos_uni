import { useRouter } from 'expo-router';
import {
  BarChart3,
  Bell,
  Building2,
  ClipboardCheck,
  LayoutDashboard,
  Menu,
  Settings,
  User as UserIcon,
  Users,
  X,
} from 'lucide-react-native';
import { useRef, useState } from 'react';
import { Animated, Dimensions, Modal, Pressable, StyleSheet, View } from 'react-native';
import { useSafeAreaInsets } from 'react-native-safe-area-context';

import { Text } from '../ui/Text';
import { useAuthStore } from '../../store/authStore';
import { colors, radius, spacing } from '../../theme/tokens';

const DRAWER_WIDTH = Math.min(300, Dimensions.get('window').width * 0.8);

const LINKS: { href: string; label: string; icon: typeof LayoutDashboard }[] = [
  { href: '/(institution)/dashboard', label: 'Dashboard / Agenda', icon: LayoutDashboard },
  { href: '/(institution)/staff', label: 'Staff', icon: Users },
  { href: '/(institution)/users', label: 'Usuarios', icon: UserIcon },
  { href: '/(institution)/verification-queue', label: 'Cola de verificación', icon: ClipboardCheck },
  { href: '/(institution)/reports', label: 'Reportes', icon: BarChart3 },
  { href: '/(institution)/settings', label: 'Configuración', icon: Settings },
];

export function InstitutionHeader({ title }: { title: string }) {
  const router = useRouter();
  const insets = useSafeAreaInsets();
  const user = useAuthStore((state) => state.user);
  const hasUnread = useAuthStore((state) => state.hasUnreadNotifications);
  const [open, setOpen] = useState(false);
  const translateX = useRef(new Animated.Value(-DRAWER_WIDTH)).current;

  const openDrawer = () => {
    setOpen(true);
    Animated.timing(translateX, { toValue: 0, duration: 220, useNativeDriver: true }).start();
  };

  const closeDrawer = () => {
    Animated.timing(translateX, { toValue: -DRAWER_WIDTH, duration: 200, useNativeDriver: true }).start(
      () => setOpen(false)
    );
  };

  return (
    <>
      <View style={[styles.header, { paddingTop: insets.top + spacing[3] }]}>
        <Pressable onPress={openDrawer} hitSlop={8}>
          <Menu size={24} color={colors.appTextPrimary} />
        </Pressable>
        <Text variant="h2" style={styles.title}>
          {title}
        </Text>
        <View style={styles.headerRight}>
          <Pressable onPress={() => router.push('/notifications')} hitSlop={8}>
            <Bell size={22} color={colors.appTextPrimary} />
            {hasUnread ? <View style={styles.dot} /> : null}
          </Pressable>
          <View style={styles.avatar}>
            <Text variant="caption" style={{ color: colors.appTextPrimary }}>
              {(user?.nombres?.[0] ?? '') + (user?.apellidos?.[0] ?? '')}
            </Text>
          </View>
        </View>
      </View>

      <Modal visible={open} transparent animationType="none" onRequestClose={closeDrawer}>
        <Pressable style={styles.backdrop} onPress={closeDrawer}>
          <Animated.View
            style={[
              styles.drawer,
              { width: DRAWER_WIDTH, paddingTop: insets.top + spacing[5] },
              { transform: [{ translateX }] },
            ]}
          >
            <View style={styles.drawerHeader}>
              <Building2 size={22} color={colors.accent500} />
              <Text variant="h2" style={styles.appText}>
                UniEventos
              </Text>
              <Pressable onPress={closeDrawer} hitSlop={8} style={styles.closeButton}>
                <X size={20} color={colors.appTextSecondary} />
              </Pressable>
            </View>

            {LINKS.map((link) => {
              const Icon = link.icon;
              return (
                <Pressable
                  key={link.href}
                  style={styles.drawerLink}
                  onPress={() => {
                    closeDrawer();
                    router.push(link.href as never);
                  }}
                >
                  <Icon size={20} color={colors.appTextSecondary} />
                  <Text variant="body" style={styles.appText}>
                    {link.label}
                  </Text>
                </Pressable>
              );
            })}
          </Animated.View>
        </Pressable>
      </Modal>
    </>
  );
}

const styles = StyleSheet.create({
  header: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
    paddingHorizontal: spacing[5],
    paddingBottom: spacing[3],
    backgroundColor: colors.appBg,
  },
  title: {
    color: colors.appTextPrimary,
  },
  headerRight: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: spacing[3],
  },
  dot: {
    position: 'absolute',
    top: -2,
    right: -2,
    width: 8,
    height: 8,
    borderRadius: 4,
    backgroundColor: colors.danger,
  },
  avatar: {
    width: 32,
    height: 32,
    borderRadius: radius.pill,
    backgroundColor: colors.accent100,
    alignItems: 'center',
    justifyContent: 'center',
  },
  backdrop: {
    flex: 1,
    backgroundColor: 'rgba(0,0,0,0.3)',
  },
  drawer: {
    height: '100%',
    backgroundColor: colors.appSurface,
    paddingHorizontal: spacing[5],
  },
  drawerHeader: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: spacing[2],
    marginBottom: spacing[6],
  },
  appText: {
    color: colors.appTextPrimary,
    flex: 1,
  },
  closeButton: {
    padding: spacing[1],
  },
  drawerLink: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: spacing[3],
    paddingVertical: spacing[3],
    borderBottomWidth: 1,
    borderBottomColor: colors.appBorder,
  },
});
