import { useQuery } from '@tanstack/react-query';
import { Link, useRouter } from 'expo-router';
import { CheckCircle2, XCircle, Loader2 } from 'lucide-react-native';
import { ScrollView, StyleSheet, View } from 'react-native';

import { Button } from '../../components/ui/Button';
import { Text } from '../../components/ui/Text';
import { ApiError, getHealth, logout as logoutRequest } from '../../services/api';
import { useAuthStore } from '../../store/authStore';
import { colors, spacing, radius } from '../../theme/tokens';

// Fase 0: todavía no hay login, así que esta es la ruta raíz ("/") temporal —
// combina el placeholder de Home (CLAUDE.md sección 2.2) con el health check
// end-to-end contra el backend, y sirve de índice para navegar el resto del
// esqueleto de pantallas mientras no existe el flujo de auth real (Fase 1).

const DEV_LINKS: { href: string; label: string }[] = [
  { href: '/(auth)/login', label: 'Auth · Login' },
  { href: '/(auth)/register', label: 'Auth · Registro' },
  { href: '/(auth)/verify-email', label: 'Auth · Verificar correo' },
  { href: '/(auth)/forgot-password', label: 'Auth · Olvidé mi contraseña' },
  { href: '/(auth)/reset-password', label: 'Auth · Nueva contraseña' },
  { href: '/(auth)/verify-document', label: 'Auth · Verificar documento' },
  { href: '/(student)/map', label: 'Estudiante · Mapa' },
  { href: '/(student)/my-calendar', label: 'Estudiante · Mi calendario' },
  { href: '/(student)/check-in', label: 'Estudiante · Código de asistencia' },
  { href: '/(student)/history', label: 'Estudiante · Historial' },
  { href: '/(student)/profile', label: 'Estudiante · Perfil' },
  { href: '/(student)/edit-profile', label: 'Estudiante · Editar perfil' },
  { href: '/(institution)/register', label: 'Institución · Registro' },
  { href: '/(institution)/pending-approval', label: 'Institución · En espera de aprobación' },
  { href: '/(institution)/dashboard', label: 'Institución · Dashboard' },
  { href: '/(institution)/events/create', label: 'Institución · Crear evento' },
  { href: '/(institution)/staff', label: 'Institución · Staff' },
  { href: '/(institution)/users', label: 'Institución · Usuarios' },
  { href: '/(institution)/settings', label: 'Institución · Configuración' },
  { href: '/(institution)/verification-queue', label: 'Institución · Cola de verificación' },
  { href: '/(platform-admin)/institutions', label: 'Super-admin · Instituciones' },
  { href: '/(platform-admin)/metrics', label: 'Super-admin · Métricas' },
];

function HealthBadge() {
  const { data, isLoading, isError } = useQuery({
    queryKey: ['health'],
    queryFn: getHealth,
    retry: false,
  });

  if (isLoading) {
    return (
      <View style={styles.healthRow}>
        <Loader2 size={20} color={colors.heroTextSecondary} />
        <Text variant="body" style={styles.healthText}>
          Consultando {'`GET /health`'}...
        </Text>
      </View>
    );
  }

  if (isError || !data) {
    return (
      <View style={styles.healthRow}>
        <XCircle size={20} color={colors.danger} />
        <Text variant="body" style={[styles.healthText, { color: colors.danger }]}>
          No se pudo conectar al backend. Verifica EXPO_PUBLIC_API_BASE_URL en mobile/.env y que
          uvicorn esté corriendo.
        </Text>
      </View>
    );
  }

  const dbOk = data.db === 'connected';
  return (
    <View style={styles.healthRow}>
      <CheckCircle2 size={20} color={colors.success} />
      <Text variant="body" style={styles.healthText}>
        Backend {data.status} · DB {data.db}
        {!dbOk ? ' (falta MONGODB_URI en backend/.env)' : ''}
      </Text>
    </View>
  );
}

function SessionCard() {
  const router = useRouter();
  const { user, accessToken, refreshToken, clearSession } = useAuthStore();

  if (!user || !accessToken || !refreshToken) {
    return (
      <Text variant="body" style={{ color: colors.heroTextSecondary }}>
        No hay sesión activa. Inicia sesión desde{' '}
        <Link href="/(auth)/login" style={{ color: colors.accent500 }}>
          Auth · Login
        </Link>
        .
      </Text>
    );
  }

  const onLogout = async () => {
    try {
      await logoutRequest(refreshToken, accessToken);
    } catch (err) {
      // Si el refresh token ya venció o el request falla, igual limpiamos la
      // sesión local — no tiene sentido bloquear el logout del lado cliente.
      if (!(err instanceof ApiError)) throw err;
    } finally {
      clearSession();
      router.replace('/(auth)/login');
    }
  };

  return (
    <View>
      <Text variant="bodyStrong" style={{ color: colors.heroTextPrimary }}>
        Hola, {user.nombres} {user.apellidos}
      </Text>
      <Text variant="caption" style={{ color: colors.heroTextSecondary, marginTop: spacing[1] }}>
        {user.correo} · {user.tipo_usuario} · {user.rol}
        {'\n'}correo_verificado: {String(user.correo_verificado)} · documento_verificado:{' '}
        {user.documento_verificado}
      </Text>
      <Button
        title="Cerrar sesión"
        variant="ghost"
        onPress={onLogout}
        style={{ marginTop: spacing[3] }}
      />
    </View>
  );
}

export default function StudentHomeScreen() {
  return (
    <ScrollView
      style={{ backgroundColor: colors.heroBg }}
      contentContainerStyle={styles.container}
    >
      <Text variant="display" style={{ color: colors.heroTextPrimary }}>
        UniEventos
      </Text>
      <Text variant="body" style={{ color: colors.heroTextSecondary, marginTop: spacing[2] }}>
        Fase 0 — scaffold. Home real (feed recomendado) se implementa en Fase 4; por ahora esta
        pantalla sirve para verificar conectividad y navegar el esqueleto.
      </Text>

      <View style={styles.card}>
        <HealthBadge />
      </View>

      <View style={styles.card}>
        <SessionCard />
      </View>

      <Text
        variant="h2"
        style={{ color: colors.heroTextPrimary, marginTop: spacing[6], marginBottom: spacing[3] }}
      >
        Pantallas placeholder
      </Text>
      {DEV_LINKS.map((item) => (
        <Link key={item.href} href={item.href as never} style={styles.link}>
          <Text variant="body" style={{ color: colors.accent500 }}>
            {item.label}
          </Text>
        </Link>
      ))}
    </ScrollView>
  );
}

const styles = StyleSheet.create({
  container: {
    padding: spacing[5],
    paddingTop: spacing[7],
    paddingBottom: spacing[7],
  },
  card: {
    marginTop: spacing[5],
    backgroundColor: colors.heroSurface,
    borderRadius: radius.lg,
    padding: spacing[4],
  },
  healthRow: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: spacing[2],
  },
  healthText: {
    color: colors.heroTextSecondary,
    flexShrink: 1,
  },
  link: {
    paddingVertical: spacing[2],
    borderBottomWidth: 1,
    borderBottomColor: colors.heroDivider,
  },
});
