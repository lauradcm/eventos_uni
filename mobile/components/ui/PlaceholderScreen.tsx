import type { LucideIcon } from 'lucide-react-native';
import { StyleSheet, View } from 'react-native';

import { Text } from './Text';
import { colors, spacing } from '../../theme/tokens';

type Props = {
  title: string;
  phase: number;
  icon: LucideIcon;
  theme?: 'hero' | 'app';
};

export function PlaceholderScreen({ title, phase, icon: Icon, theme = 'app' }: Props) {
  const isHero = theme === 'hero';
  return (
    <View
      style={[
        styles.container,
        { backgroundColor: isHero ? colors.heroBg : colors.appBg },
      ]}
    >
      <Icon
        size={40}
        strokeWidth={1.5}
        color={isHero ? colors.heroTextPrimary : colors.accent500}
      />
      <Text
        variant="h1"
        style={{ color: isHero ? colors.heroTextPrimary : colors.appTextPrimary, marginTop: spacing[4] }}
      >
        {title}
      </Text>
      <Text
        variant="body"
        style={{
          color: isHero ? colors.heroTextSecondary : colors.appTextSecondary,
          marginTop: spacing[2],
          textAlign: 'center',
        }}
      >
        Pantalla &quot;{title}&quot; — pendiente de implementar en Fase {phase}.
      </Text>
    </View>
  );
}

const styles = StyleSheet.create({
  container: {
    flex: 1,
    alignItems: 'center',
    justifyContent: 'center',
    paddingHorizontal: spacing[6],
  },
});
