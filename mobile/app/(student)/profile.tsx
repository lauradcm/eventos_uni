import { useRouter } from 'expo-router';
import { Bell, ChevronRight, ScanLine, User as UserIcon } from 'lucide-react-native';
import { useState } from 'react';
import { Pressable, ScrollView, StyleSheet, Switch, View } from 'react-native';

import { FloatingTabBar } from '../../components/navigation/FloatingTabBar';
import { Button } from '../../components/ui/Button';
import { Text } from '../../components/ui/Text';
import { ApiError, deleteAccount, logout as logoutRequest } from '../../services/api';
import { useAuthStore } from '../../store/authStore';
import { colors, radius, spacing } from '../../theme/tokens';

function Row({
  icon,
  label,
  value,
  onPress,
}: {
  icon: React.ReactNode;
  label: string;
  value?: string;
  onPress?: () => void;
}) {
  return (
    <Pressable onPress={onPress} style={styles.row} disabled={!onPress}>
      <View style={styles.rowLeft}>
        {icon}
        <Text variant="body" style={styles.appText}>
          {label}
        </Text>
      </View>
      <View style={styles.rowRight}>
        {value ? (
          <Text variant="caption" style={styles.appTextSecondary}>
            {value}
          </Text>
        ) : null}
        {onPress ? <ChevronRight size={18} color={colors.appTextSecondary} /> : null}
      </View>
    </Pressable>
  );
}

export default function ProfileScreen() {
  const router = useRouter();
  const { user, accessToken, refreshToken, clearSession } = useAuthStore();
  const [notificationsEnabled, setNotificationsEnabled] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [confirmDelete, setConfirmDelete] = useState(false);

  if (!user) {
    router.replace('/(auth)/login');
    return null;
  }

  const onLogout = async () => {
    if (accessToken && refreshToken) {
      try {
        await logoutRequest(refreshToken, accessToken);
      } catch {
        // limpiamos la sesión local aunque el logout remoto falle.
      }
    }
    clearSession();
    router.replace('/(auth)/login');
  };

  const onDelete = async () => {
    if (!accessToken) return;
    if (!confirmDelete) {
      setConfirmDelete(true);
      return;
    }
    try {
      await deleteAccount(accessToken);
      clearSession();
      router.replace('/(auth)/login');
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'No se pudo eliminar la cuenta.');
    }
  };

  return (
    <View style={styles.flex}>
    <ScrollView style={styles.flex} contentContainerStyle={styles.container}>
      <View style={styles.avatarWrap}>
        <View style={styles.avatar}>
          <UserIcon size={32} color={colors.appTextSecondary} />
        </View>
        <Text variant="h1" style={styles.appText}>
          {user.nombres} {user.apellidos}
        </Text>
        <Text variant="caption" style={styles.appTextSecondary}>
          {user.correo}
        </Text>
        <Text variant="caption" style={[styles.appTextSecondary, { marginTop: spacing[1] }]}>
          {user.tipo_usuario} · {user.rol} · correo_verificado: {String(user.correo_verificado)} ·
          documento_verificado: {user.documento_verificado}
        </Text>
      </View>

      <View style={styles.card}>
        <Row
          icon={<UserIcon size={20} color={colors.appTextSecondary} />}
          label="Editar perfil"
          onPress={() => router.push('/(student)/edit-profile')}
        />
        {user.tipo_usuario === 'universitario' && user.documento_verificado !== 'verificado' ? (
          <Row
            icon={<ScanLine size={20} color={colors.appTextSecondary} />}
            label="Verificar documento"
            value={user.documento_verificado}
            onPress={() => router.push('/(auth)/verify-document')}
          />
        ) : null}
        <Row
          icon={<Bell size={20} color={colors.appTextSecondary} />}
          label="Ver notificaciones"
          onPress={() => router.push('/notifications')}
        />
        <View style={styles.row}>
          <View style={styles.rowLeft}>
            <Bell size={20} color={colors.appTextSecondary} />
            <Text variant="body" style={styles.appText}>
              Notificaciones push
            </Text>
          </View>
          <Switch value={notificationsEnabled} onValueChange={setNotificationsEnabled} />
        </View>
      </View>

      {error ? (
        <Text variant="body" style={{ color: colors.danger, marginTop: spacing[3] }}>
          {error}
        </Text>
      ) : null}

      <Button
        theme="app"
        title="Cerrar sesión"
        variant="ghost"
        onPress={onLogout}
        style={{ marginTop: spacing[5] }}
      />
      <Button
        theme="app"
        title={confirmDelete ? '¿Seguro? Toca de nuevo para confirmar' : 'Eliminar cuenta'}
        variant="danger"
        onPress={onDelete}
        style={{ marginTop: spacing[3] }}
      />
    </ScrollView>
    <FloatingTabBar />
    </View>
  );
}

const styles = StyleSheet.create({
  flex: {
    flex: 1,
    backgroundColor: colors.appBg,
  },
  container: {
    padding: spacing[5],
    paddingTop: spacing[7],
    paddingBottom: spacing[7],
  },
  avatarWrap: {
    alignItems: 'center',
    marginBottom: spacing[6],
  },
  avatar: {
    width: 72,
    height: 72,
    borderRadius: radius.pill,
    backgroundColor: colors.appSurface,
    borderWidth: 1,
    borderColor: colors.appBorder,
    alignItems: 'center',
    justifyContent: 'center',
    marginBottom: spacing[3],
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
  },
  row: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    paddingVertical: spacing[4],
    paddingHorizontal: spacing[4],
    borderBottomWidth: 1,
    borderBottomColor: colors.appBorder,
  },
  rowLeft: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: spacing[3],
  },
  rowRight: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: spacing[2],
  },
});
