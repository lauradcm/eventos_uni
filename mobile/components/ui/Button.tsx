import { ActivityIndicator, Pressable, StyleSheet, type PressableProps } from 'react-native';

import { Text } from './Text';
import { colors, radius, spacing } from '../../theme/tokens';

type Variant = 'primary' | 'ghost' | 'danger';

type Props = PressableProps & {
  title: string;
  variant?: Variant;
  loading?: boolean;
  theme?: 'hero' | 'app';
};

// DESIGN.md 7.4 — primario: accent-500, radius-pill, alto 52px (igual en
// ambos temas). Ghost cambia de borde/texto según el tema del fondo donde
// vive (sheet oscuro de auth vs. formularios claros de institución).
export function Button({
  title,
  variant = 'primary',
  loading,
  theme = 'hero',
  disabled,
  style,
  ...rest
}: Props) {
  const isDisabled = disabled || loading;
  const isApp = theme === 'app';
  return (
    <Pressable
      disabled={isDisabled}
      style={[
        styles.base,
        variant === 'primary' ? styles.primary : null,
        variant === 'ghost' ? (isApp ? styles.ghostApp : styles.ghostHero) : null,
        variant === 'danger' ? styles.danger : null,
        isDisabled ? styles.disabled : null,
        style as object,
      ]}
      {...rest}
    >
      {loading ? (
        <ActivityIndicator
          color={
            variant === 'ghost'
              ? isApp
                ? colors.appTextPrimary
                : colors.heroTextPrimary
              : '#FFFFFF'
          }
        />
      ) : (
        <Text
          variant="button"
          style={
            variant === 'ghost'
              ? isApp
                ? styles.ghostTextApp
                : styles.ghostTextHero
              : styles.solidText
          }
        >
          {title}
        </Text>
      )}
    </Pressable>
  );
}

const styles = StyleSheet.create({
  base: {
    height: 52,
    borderRadius: radius.pill,
    alignItems: 'center',
    justifyContent: 'center',
    paddingHorizontal: spacing[5],
  },
  primary: {
    backgroundColor: colors.accent500,
  },
  danger: {
    backgroundColor: colors.danger,
  },
  ghostHero: {
    backgroundColor: 'transparent',
    borderWidth: 1,
    borderColor: colors.heroDivider,
  },
  ghostApp: {
    backgroundColor: 'transparent',
    borderWidth: 1,
    borderColor: colors.appBorder,
  },
  disabled: {
    opacity: 0.5,
  },
  solidText: {
    color: '#FFFFFF',
  },
  ghostTextHero: {
    color: colors.heroTextPrimary,
  },
  ghostTextApp: {
    color: colors.appTextPrimary,
  },
});
