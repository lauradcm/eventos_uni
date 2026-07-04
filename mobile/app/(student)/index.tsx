import { useQuery } from '@tanstack/react-query';
import { Link, useRouter } from 'expo-router';
import { CheckCircle2, XCircle, Loader2 } from 'lucide-react-native';
import { useState } from 'react';
import { Pressable, ScrollView, StyleSheet, View } from 'react-native';

import { EventCard } from '../../components/events/EventCard';
import { FloatingTabBar } from '../../components/navigation/FloatingTabBar';
import { Button } from '../../components/ui/Button';
import { Text } from '../../components/ui/Text';
import { TextField } from '../../components/ui/TextField';
import { ApiError, getHealth, listEvents, logout as logoutRequest } from '../../services/api';
import { useAuthStore } from '../../store/authStore';
import { colors, spacing, radius } from '../../theme/tokens';

// Enlaces de navegación directa a pantallas que todavía no tienen un flujo
// natural para llegar a ellas desde la UI (recuperación de contraseña,
// pantallas de fases futuras, etc.) — quedan colapsados al final de Home.
const DEV_LINKS: { href: string; label: string }[] = [
  { href: '/(auth)/forgot-password', label: 'Auth · Olvidé mi contraseña' },
  { href: '/(auth)/verify-document', label: 'Auth · Verificar documento' },
  { href: '/(student)/check-in', label: 'Estudiante · Código de asistencia (Fase 7)' },
  { href: '/(institution)/register', label: 'Institución · Registro' },
  { href: '/(institution)/pending-approval', label: 'Institución · En espera de aprobación' },
  { href: '/(institution)/staff', label: 'Institución · Staff' },
  { href: '/(institution)/users', label: 'Institución · Usuarios' },
  { href: '/(institution)/settings', label: 'Institución · Configuración' },
  { href: '/(institution)/verification-queue', label: 'Institución · Cola de verificación' },
  { href: '/(platform-admin)/institutions', label: 'Super-admin · Instituciones' },
  { href: '/(platform-admin)/metrics', label: 'Super-admin · Métricas (Fase 11)' },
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
          No se pudo conectar al backend.
        </Text>
      </View>
    );
  }

  return (
    <View style={styles.healthRow}>
      <CheckCircle2 size={20} color={colors.success} />
      <Text variant="body" style={styles.healthText}>
        Backend {data.status} · DB {data.db}
      </Text>
    </View>
  );
}

const CATEGORIA_FILTERS: { value: string | undefined; label: string }[] = [
  { value: undefined, label: 'Todos' },
  { value: 'conferencia', label: 'Conferencias' },
  { value: 'taller', label: 'Talleres' },
  { value: 'hackathon', label: 'Hackathons' },
  { value: 'seminario', label: 'Seminarios' },
];

export default function StudentHomeScreen() {
  const router = useRouter();
  const { user, accessToken, refreshToken, clearSession } = useAuthStore();
  const [q, setQ] = useState('');
  const [categoria, setCategoria] = useState<string | undefined>(undefined);
  const [showDevLinks, setShowDevLinks] = useState(false);

  const eventsQuery = useQuery({
    queryKey: ['events', 'feed', q, categoria],
    queryFn: () =>
      listEvents({ q: q || undefined, categoria: categoria as never }, accessToken!),
    enabled: !!accessToken,
  });

  const onLogout = async () => {
    if (accessToken && refreshToken) {
      try {
        await logoutRequest(refreshToken, accessToken);
      } catch (err) {
        if (!(err instanceof ApiError)) throw err;
      }
    }
    clearSession();
    router.replace('/(auth)/login');
  };

  if (!user || !accessToken) {
    return (
      <View style={[styles.heroSection, styles.centered]}>
        <Text variant="h1" style={styles.heroTitle}>
          UniEventos
        </Text>
        <Text variant="body" style={[styles.heroSubtitle, { textAlign: 'center' }]}>
          Inicia sesión para ver tus eventos recomendados.
        </Text>
        <Button
          title="Iniciar sesión"
          onPress={() => router.push('/(auth)/login')}
          style={{ marginTop: spacing[5], alignSelf: 'stretch' }}
        />
      </View>
    );
  }

  const events = eventsQuery.data ?? [];
  const enCurso = events.filter((e) => e.estado === 'en_curso').length;
  const pagados = events.filter((e) => e.es_pagado).length;

  return (
    <View style={styles.flex}>
      <ScrollView style={styles.flex}>
      <View style={styles.heroSection}>
        <Text variant="display" style={styles.heroTitle}>
          Hola, {user.nombres}{'\n'}¿listo para tu próximo evento?
        </Text>
        <View style={styles.countersRow}>
          <View style={styles.counter}>
            <Text variant="h1" style={styles.heroTitle}>
              {events.length}
            </Text>
            <Text variant="caption" style={styles.heroSubtitle}>
              Disponibles
            </Text>
          </View>
          <View style={styles.counter}>
            <Text variant="h1" style={styles.heroTitle}>
              {enCurso}
            </Text>
            <Text variant="caption" style={styles.heroSubtitle}>
              En curso
            </Text>
          </View>
          <View style={styles.counter}>
            <Text variant="h1" style={styles.heroTitle}>
              {pagados}
            </Text>
            <Text variant="caption" style={styles.heroSubtitle}>
              Pagados
            </Text>
          </View>
        </View>
        <Button
          title="Buscar eventos cerca de mí"
          onPress={() => router.push('/(student)/map')}
          style={{ marginTop: spacing[5] }}
        />
      </View>

      <View style={styles.contentSection}>
        <TextField
          theme="app"
          label=""
          placeholder="Buscar eventos..."
          value={q}
          onChangeText={setQ}
        />

        <View style={styles.filtersRow}>
          {CATEGORIA_FILTERS.map((option) => {
            const active = categoria === option.value;
            return (
              <Pressable
                key={option.label}
                onPress={() => setCategoria(option.value)}
                style={[styles.filterChip, active ? styles.filterChipActive : null]}
              >
                <Text
                  variant="caption"
                  style={active ? styles.filterChipTextActive : styles.appTextSecondary}
                >
                  {option.label}
                </Text>
              </Pressable>
            );
          })}
        </View>

        {eventsQuery.isLoading ? (
          <Text variant="body" style={styles.appTextSecondary}>
            Cargando eventos...
          </Text>
        ) : null}
        {eventsQuery.isError ? (
          <Text variant="body" style={{ color: colors.danger }}>
            No se pudieron cargar los eventos.
          </Text>
        ) : null}
        {!eventsQuery.isLoading && events.length === 0 ? (
          <Text variant="body" style={styles.appTextSecondary}>
            No hay eventos disponibles por ahora.
          </Text>
        ) : null}

        {events.map((event) => (
          <EventCard key={event.id} event={event} />
        ))}

        <View style={styles.card}>
          <HealthBadge />
        </View>

        <Text
          variant="bodyStrong"
          style={styles.appTextSecondary}
          onPress={() => setShowDevLinks((v) => !v)}
        >
          {showDevLinks ? 'Ocultar' : 'Mostrar'} accesos directos de desarrollo
        </Text>
        {showDevLinks
          ? DEV_LINKS.map((item) => (
              <Link key={item.href} href={item.href as never} style={styles.link}>
                <Text variant="body" style={{ color: colors.accent500 }}>
                  {item.label}
                </Text>
              </Link>
            ))
          : null}

        <Pressable onPress={onLogout} style={{ marginTop: spacing[5] }}>
          <Text variant="body" style={{ color: colors.danger, textAlign: 'center' }}>
            Cerrar sesión
          </Text>
        </Pressable>
      </View>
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
  centered: {
    alignItems: 'center',
    justifyContent: 'center',
  },
  heroSection: {
    backgroundColor: colors.heroBg,
    padding: spacing[5],
    paddingTop: spacing[7],
    paddingBottom: spacing[6],
  },
  heroTitle: {
    color: colors.heroTextPrimary,
  },
  heroSubtitle: {
    color: colors.heroTextSecondary,
    marginTop: spacing[2],
  },
  countersRow: {
    flexDirection: 'row',
    gap: spacing[6],
    marginTop: spacing[5],
  },
  counter: {
    alignItems: 'flex-start',
  },
  contentSection: {
    padding: spacing[5],
    paddingBottom: spacing[7],
  },
  appTextSecondary: {
    color: colors.appTextSecondary,
    marginTop: spacing[3],
  },
  filtersRow: {
    flexDirection: 'row',
    flexWrap: 'wrap',
    gap: spacing[2],
    marginTop: spacing[3],
  },
  filterChip: {
    paddingVertical: spacing[1],
    paddingHorizontal: spacing[3],
    borderRadius: radius.pill,
    borderWidth: 1,
    borderColor: colors.appBorder,
  },
  filterChipActive: {
    backgroundColor: colors.accent500,
    borderColor: colors.accent500,
  },
  filterChipTextActive: {
    color: '#FFFFFF',
  },
  card: {
    marginTop: spacing[5],
    backgroundColor: colors.appSurface,
    borderRadius: radius.lg,
    borderWidth: 1,
    borderColor: colors.appBorder,
    padding: spacing[4],
  },
  healthRow: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: spacing[2],
  },
  healthText: {
    color: colors.appTextSecondary,
    flexShrink: 1,
  },
  link: {
    paddingVertical: spacing[2],
    borderBottomWidth: 1,
    borderBottomColor: colors.appBorder,
  },
});
