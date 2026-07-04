import { usePathname, useRouter } from 'expo-router';
import { Pressable, StyleSheet, View } from 'react-native';
import { useSafeAreaInsets } from 'react-native-safe-area-context';

import { Text } from '../ui/Text';
import { colors, spacing } from '../../theme/tokens';

const TABS = [
  { href: '/(platform-admin)/institutions', path: '/institutions', label: 'Instituciones' },
  { href: '/(platform-admin)/metrics', path: '/metrics', label: 'Métricas' },
  { href: '/(platform-admin)/abuse-reports', path: '/abuse-reports', label: 'Reportes de abuso' },
] as const;

export function PlatformAdminTabs() {
  const router = useRouter();
  const pathname = usePathname();
  const insets = useSafeAreaInsets();

  return (
    <View style={[styles.row, { paddingTop: insets.top + spacing[3] }]}>
      {TABS.map((tab) => {
        const active = pathname === tab.path;
        return (
          <Pressable key={tab.path} onPress={() => router.push(tab.href)} style={styles.tab}>
            <Text variant="body" style={active ? styles.activeText : styles.text}>
              {tab.label}
            </Text>
            {active ? <View style={styles.underline} /> : null}
          </Pressable>
        );
      })}
    </View>
  );
}

const styles = StyleSheet.create({
  row: {
    flexDirection: 'row',
    paddingHorizontal: spacing[5],
    paddingBottom: spacing[3],
    gap: spacing[5],
    backgroundColor: colors.appBg,
  },
  tab: {
    paddingBottom: spacing[2],
  },
  text: {
    color: colors.appTextSecondary,
  },
  activeText: {
    color: colors.appTextPrimary,
  },
  underline: {
    height: 2,
    backgroundColor: colors.accent500,
    marginTop: spacing[1],
    borderRadius: 1,
  },
});
