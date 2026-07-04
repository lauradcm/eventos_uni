import { Link, Stack } from 'expo-router';
import { StyleSheet, View } from 'react-native';

import { Text } from '../components/ui/Text';
import { colors, spacing } from '../theme/tokens';

export default function NotFoundScreen() {
  return (
    <>
      <Stack.Screen options={{ title: 'No encontrado' }} />
      <View style={[styles.container, { backgroundColor: colors.appBg }]}>
        <Text variant="h1" style={{ color: colors.appTextPrimary }}>
          Esta pantalla no existe.
        </Text>
        <Link href="/" style={styles.link}>
          <Text variant="body" style={{ color: colors.accent500 }}>
            Volver al inicio
          </Text>
        </Link>
      </View>
    </>
  );
}

const styles = StyleSheet.create({
  container: {
    flex: 1,
    alignItems: 'center',
    justifyContent: 'center',
    padding: spacing[5],
  },
  link: {
    marginTop: spacing[4],
    paddingVertical: spacing[3],
  },
});
