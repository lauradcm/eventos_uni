import { useRouter, usePathname } from 'expo-router';
import { Compass, Home, CalendarDays, User } from 'lucide-react-native';
import { Pressable, StyleSheet, View } from 'react-native';
import { useSafeAreaInsets } from 'react-native-safe-area-context';

import { useAuthStore } from '../../store/authStore';
import { colors, elevation, radius, spacing } from '../../theme/tokens';

// DESIGN.md 6.1 — pill flotante tema Hero para el rol estudiante/público.
// El diseño pide un degradado accent-500→600; no hay `expo-linear-gradient`
// instalado y esta fase no agrega dependencias nuevas, así que se usa
// `accent500` sólido (mismo lenguaje visual, sin el degradado).
const TABS: { href: '/(student)' | '/(student)/map' | '/(student)/my-calendar' | '/(student)/profile'; icon: typeof Home; path: string }[] = [
  { href: '/(student)', icon: Home, path: '/' },
  { href: '/(student)/map', icon: Compass, path: '/map' },
  { href: '/(student)/my-calendar', icon: CalendarDays, path: '/my-calendar' },
  { href: '/(student)/profile', icon: User, path: '/profile' },
];

export function FloatingTabBar() {
  const router = useRouter();
  const pathname = usePathname();
  const insets = useSafeAreaInsets();
  const hasUnread = useAuthStore((state) => state.hasUnreadNotifications);

  return (
    <View pointerEvents="box-none" style={[styles.wrap, { bottom: insets.bottom + spacing[4] }]}>
      <View style={[styles.pill, elevation.floatingNav]}>
        {TABS.map((tab) => {
          const active = pathname === tab.path;
          const Icon = tab.icon;
          const showBadge = tab.path === '/profile' && hasUnread;
          return (
            <Pressable
              key={tab.path}
              onPress={() => router.push(tab.href)}
              style={styles.tabButton}
              hitSlop={8}
            >
              <View style={[styles.iconWrap, active ? styles.iconWrapActive : null]}>
                <Icon size={22} color={active ? colors.accent500 : '#FFFFFF'} strokeWidth={active ? 2 : 1.5} />
                {showBadge ? <View style={styles.badge} /> : null}
              </View>
            </Pressable>
          );
        })}
      </View>
    </View>
  );
}

const styles = StyleSheet.create({
  wrap: {
    position: 'absolute',
    left: spacing[6],
    right: spacing[6],
  },
  pill: {
    height: 64,
    borderRadius: radius.pill,
    backgroundColor: colors.accent500,
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-evenly',
  },
  tabButton: {
    alignItems: 'center',
    justifyContent: 'center',
    width: 48,
    height: 48,
  },
  iconWrap: {
    width: 40,
    height: 40,
    borderRadius: radius.pill,
    alignItems: 'center',
    justifyContent: 'center',
  },
  iconWrapActive: {
    backgroundColor: '#FFFFFF',
  },
  badge: {
    position: 'absolute',
    top: 2,
    right: 4,
    width: 8,
    height: 8,
    borderRadius: 4,
    backgroundColor: colors.danger,
    borderWidth: 1,
    borderColor: colors.accent500,
  },
});
