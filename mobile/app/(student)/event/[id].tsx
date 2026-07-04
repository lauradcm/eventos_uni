import { useQuery, useQueryClient } from '@tanstack/react-query';
import * as Linking from 'expo-linking';
import { useLocalSearchParams, useRouter } from 'expo-router';
import { CalendarClock, MapPin, ScanLine, Share2, Users } from 'lucide-react-native';
import { useState } from 'react';
import { Pressable, ScrollView, Share, StyleSheet, View } from 'react-native';

import { StarRating } from '../../../components/reviews/StarRating';
import { Button } from '../../../components/ui/Button';
import { ReportButton } from '../../../components/ui/ReportButton';
import { Text } from '../../../components/ui/Text';
import {
  ApiError,
  cancelRegistration,
  getEvent,
  listMyRegistrations,
  listReviewsForEvent,
  registerToEvent,
} from '../../../services/api';
import { useAuthStore } from '../../../store/authStore';
import { colors, radius, spacing } from '../../../theme/tokens';

export default function EventDetailScreen() {
  const { id } = useLocalSearchParams<{ id: string }>();
  const router = useRouter();
  const queryClient = useQueryClient();
  const { user, accessToken } = useAuthStore();
  const [actionError, setActionError] = useState<string | null>(null);
  const [actionMessage, setActionMessage] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  const eventQuery = useQuery({
    queryKey: ['events', id],
    queryFn: () => getEvent(id!, accessToken!),
    enabled: !!accessToken && !!id,
  });

  const registrationsQuery = useQuery({
    queryKey: ['registrations', 'me'],
    queryFn: () => listMyRegistrations(accessToken!),
    enabled: !!accessToken,
  });

  const reviewsQuery = useQuery({
    queryKey: ['events', id, 'reviews'],
    queryFn: () => listReviewsForEvent(id!, accessToken!),
    enabled: !!accessToken && !!id,
  });

  const event = eventQuery.data;
  const myRegistration = registrationsQuery.data?.find(
    (r) => r.evento_id === id && r.estado_inscripcion !== 'cancelado'
  );

  const refresh = () => {
    queryClient.invalidateQueries({ queryKey: ['events', id] });
    queryClient.invalidateQueries({ queryKey: ['registrations', 'me'] });
  };

  const onInscribirme = async () => {
    if (!accessToken || !id) return;
    setActionError(null);
    setActionMessage(null);
    setBusy(true);
    try {
      const registration = await registerToEvent(id, {}, accessToken);
      if (registration.requiere_pago) {
        router.push(`/(student)/checkout/${registration.id}`);
        return;
      }
      setActionMessage(
        registration.estado_inscripcion === 'confirmado'
          ? 'Inscripción confirmada.'
          : 'No había cupo — quedaste en lista de espera.'
      );
      refresh();
    } catch (err) {
      setActionError(err instanceof ApiError ? err.message : 'No se pudo completar la inscripción.');
    } finally {
      setBusy(false);
    }
  };

  const onShare = async () => {
    if (!event) return;
    // CU-13 — deep link real: `(student)` es un grupo invisible en la URL de
    // expo-router, así que la ruta pública es `/event/{id}` sin el prefijo.
    const url = Linking.createURL(`/event/${event.id}`);
    try {
      await Share.share({
        message: `Mira este evento en UniEventos: ${event.titulo}\n${url}`,
        url,
      });
    } catch {
      // el usuario canceló el share sheet — no es un error real.
    }
  };

  const onCancelar = async () => {
    if (!accessToken || !myRegistration) return;
    setBusy(true);
    setActionError(null);
    try {
      await cancelRegistration(myRegistration.id, accessToken);
      setActionMessage('Inscripción cancelada.');
      refresh();
    } catch (err) {
      setActionError(err instanceof ApiError ? err.message : 'No se pudo cancelar.');
    } finally {
      setBusy(false);
    }
  };

  if (!event) {
    return (
      <View style={[styles.hero, styles.centered]}>
        <Text variant="body" style={styles.heroTextSecondary}>
          {eventQuery.isLoading ? 'Cargando evento...' : 'Evento no encontrado.'}
        </Text>
      </View>
    );
  }

  const sinCupo = event.cupo_maximo !== null && event.inscritos_actuales >= event.cupo_maximo;

  return (
    <ScrollView style={styles.flex}>
      <View style={styles.hero}>
        <Pressable onPress={onShare} style={styles.shareButton} hitSlop={8}>
          <Share2 size={18} color="#FFFFFF" />
        </Pressable>
        {event.ubicacion.ciudad ? (
          <Text variant="caption" style={styles.heroTextSecondary}>
            {event.ubicacion.ciudad}
          </Text>
        ) : null}
        <Text variant="display" style={styles.heroTextPrimary}>
          {event.titulo}
        </Text>
      </View>

      <View style={styles.sheet}>
        <View style={styles.metaRow}>
          <CalendarClock size={18} color={colors.appTextSecondary} />
          <Text variant="body" style={styles.appTextSecondary}>
            {new Date(event.fecha_hora_inicio).toLocaleString('es-PE')}
          </Text>
        </View>
        <View style={styles.metaRow}>
          <MapPin size={18} color={colors.appTextSecondary} />
          <Text variant="body" style={styles.appTextSecondary}>
            {event.modalidad}
            {event.ubicacion.direccion ? ` · ${event.ubicacion.direccion}` : ''}
          </Text>
        </View>
        {event.cupo_maximo !== null ? (
          <View style={styles.metaRow}>
            <Users size={18} color={colors.appTextSecondary} />
            <Text variant="body" style={styles.appTextSecondary}>
              {event.inscritos_actuales}/{event.cupo_maximo} inscritos
              {event.en_espera_actual > 0 ? ` · ${event.en_espera_actual} en espera` : ''}
            </Text>
          </View>
        ) : null}
        {event.requiere_verificacion_documento ? (
          <View style={styles.metaRow}>
            <ScanLine size={18} color={colors.info} />
            <Text variant="body" style={{ color: colors.info }}>
              Requiere documento de identidad verificado
            </Text>
          </View>
        ) : null}

        <Text variant="h2" style={[styles.appText, { marginTop: spacing[5] }]}>
          Acerca de
        </Text>
        <Text variant="body" style={[styles.appTextSecondary, { marginTop: spacing[2] }]}>
          {event.descripcion}
        </Text>
        <View style={{ marginTop: spacing[3] }}>
          <ReportButton tipoEntidad="evento" entidadId={event.id} />
        </View>

        {actionError ? (
          <Text variant="body" style={{ color: colors.danger, marginTop: spacing[4] }}>
            {actionError}
          </Text>
        ) : null}
        {actionMessage ? (
          <Text variant="body" style={{ color: colors.success, marginTop: spacing[4] }}>
            {actionMessage}
          </Text>
        ) : null}

        {user?.tipo_usuario === 'universitario' &&
        event.requiere_verificacion_documento &&
        user.documento_verificado !== 'verificado' ? (
          <Text variant="caption" style={{ color: colors.warning, marginTop: spacing[3] }}>
            Tu documento aún no está verificado — no podrás inscribirte hasta verificarlo.
          </Text>
        ) : null}

        {myRegistration ? (
          <View style={{ marginTop: spacing[5] }}>
            <Text variant="bodyStrong" style={styles.appText}>
              Tu inscripción: {myRegistration.estado_inscripcion}
              {myRegistration.requiere_pago ? ' · pago pendiente' : ''}
            </Text>
            {myRegistration.requiere_pago ? (
              <Button
                theme="app"
                title="Ir a pagar"
                onPress={() => router.push(`/(student)/checkout/${myRegistration.id}`)}
                style={{ marginTop: spacing[3] }}
              />
            ) : (
              <Button
                theme="app"
                variant="danger"
                title="Cancelar inscripción"
                onPress={onCancelar}
                loading={busy}
                style={{ marginTop: spacing[3] }}
              />
            )}
          </View>
        ) : (
          <Button
            theme="app"
            title={sinCupo ? 'Unirme a lista de espera' : 'Inscribirme'}
            onPress={onInscribirme}
            loading={busy}
            style={{ marginTop: spacing[5] }}
          />
        )}

        <Text variant="h2" style={[styles.appText, { marginTop: spacing[6] }]}>
          Reseñas
          {event.total_resenas > 0
            ? ` · ${event.calificacion_promedio.toFixed(1)} (${event.total_resenas})`
            : ''}
        </Text>
        {reviewsQuery.data?.items.length === 0 ? (
          <Text variant="body" style={[styles.appTextSecondary, { marginTop: spacing[2] }]}>
            Todavía no hay reseñas para este evento.
          </Text>
        ) : null}
        {(reviewsQuery.data?.items ?? []).map((review) => (
          <View key={review.id} style={styles.reviewCard}>
            <StarRating value={review.calificacion} size={16} />
            <Text variant="bodyStrong" style={[styles.appText, { marginTop: spacing[1] }]}>
              {review.usuario_nombres} {review.usuario_apellidos}
            </Text>
            {review.comentario ? (
              <Text variant="body" style={styles.appTextSecondary}>
                {review.comentario}
              </Text>
            ) : null}
            <View style={{ marginTop: spacing[2] }}>
              <ReportButton tipoEntidad="resena" entidadId={review.id} />
            </View>
          </View>
        ))}
      </View>
    </ScrollView>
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
  hero: {
    backgroundColor: colors.heroBg,
    padding: spacing[5],
    paddingTop: spacing[7],
    paddingBottom: spacing[6],
    minHeight: 160,
  },
  shareButton: {
    position: 'absolute',
    top: spacing[7],
    right: spacing[5],
    width: 40,
    height: 40,
    borderRadius: radius.pill,
    backgroundColor: 'rgba(0,0,0,0.35)',
    alignItems: 'center',
    justifyContent: 'center',
    zIndex: 1,
  },
  heroTextPrimary: {
    color: colors.heroTextPrimary,
    marginTop: spacing[2],
  },
  heroTextSecondary: {
    color: colors.heroTextSecondary,
  },
  sheet: {
    backgroundColor: colors.appSurface,
    borderTopLeftRadius: radius.xl,
    borderTopRightRadius: radius.xl,
    marginTop: -radius.xl,
    padding: spacing[5],
    paddingBottom: spacing[7],
  },
  appText: {
    color: colors.appTextPrimary,
  },
  appTextSecondary: {
    color: colors.appTextSecondary,
  },
  metaRow: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: spacing[2],
    marginTop: spacing[2],
  },
  reviewCard: {
    borderTopWidth: 1,
    borderTopColor: colors.appBorder,
    paddingTop: spacing[3],
    marginTop: spacing[3],
  },
});
