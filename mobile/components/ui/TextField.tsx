import { StyleSheet, TextInput, View, type TextInputProps } from 'react-native';

import { Text } from './Text';
import { colors, radius, spacing } from '../../theme/tokens';

type Props = TextInputProps & {
  label: string;
  error?: string;
  theme?: 'hero' | 'app';
};

// DESIGN.md 7.6 — variante Hero (sheet oscuro de auth) y variante Claro
// (formularios de institución/settings, fondo app-surface/borde app-border).
export function TextField({ label, error, theme = 'hero', style, ...rest }: Props) {
  const isApp = theme === 'app';
  return (
    <View style={styles.container}>
      <Text variant="caption" style={isApp ? styles.labelApp : styles.labelHero}>
        {label}
      </Text>
      <TextInput
        placeholderTextColor={isApp ? colors.appTextSecondary : colors.heroTextSecondary}
        style={[
          styles.input,
          isApp ? styles.inputApp : styles.inputHero,
          error ? styles.inputError : null,
          style,
        ]}
        {...rest}
      />
      {error ? (
        <Text variant="caption" style={styles.error}>
          {error}
        </Text>
      ) : null}
    </View>
  );
}

const styles = StyleSheet.create({
  container: {
    marginBottom: spacing[4],
  },
  labelHero: {
    color: colors.heroTextSecondary,
    marginBottom: spacing[2],
  },
  labelApp: {
    color: colors.appTextSecondary,
    marginBottom: spacing[2],
  },
  input: {
    height: 52,
    borderRadius: radius.md,
    borderWidth: 1,
    paddingHorizontal: spacing[4],
    fontSize: 15,
  },
  inputHero: {
    borderColor: colors.heroDivider,
    backgroundColor: colors.heroSurface,
    color: colors.heroTextPrimary,
  },
  inputApp: {
    borderColor: colors.appBorder,
    backgroundColor: colors.appSurface,
    color: colors.appTextPrimary,
  },
  inputError: {
    borderColor: colors.danger,
  },
  error: {
    color: colors.danger,
    marginTop: spacing[2],
  },
});
