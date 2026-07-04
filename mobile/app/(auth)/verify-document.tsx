import { CameraView, useCameraPermissions } from 'expo-camera';
import { useRouter } from 'expo-router';
import { CheckCircle2, Clock, ScanLine, XCircle } from 'lucide-react-native';
import { useRef, useState } from 'react';
import { Image, Pressable, StyleSheet, View } from 'react-native';

import { Button } from '../../components/ui/Button';
import { Text } from '../../components/ui/Text';
import { ApiError, submitDocumentVerification } from '../../services/api';
import { useAuthStore } from '../../store/authStore';
import { colors, radius, spacing } from '../../theme/tokens';
import type { DocumentVerificationPublic, TipoDocumento } from '../../types/documentVerification';

type CapturedPhoto = { uri: string };

const TIPO_OPTIONS: { value: TipoDocumento; label: string }[] = [
  { value: 'carnet_universitario', label: 'Carné universitario' },
  { value: 'dni', label: 'DNI' },
];

function ResultView({ result }: { result: DocumentVerificationPublic }) {
  const router = useRouter();
  const icon =
    result.resultado === 'aprobado_automatico' ? (
      <CheckCircle2 size={48} color={colors.success} />
    ) : result.resultado === 'pendiente_revision' ? (
      <Clock size={48} color={colors.warning} />
    ) : (
      <XCircle size={48} color={colors.danger} />
    );

  const message =
    result.resultado === 'aprobado_automatico'
      ? 'Documento verificado automáticamente.'
      : result.resultado === 'pendiente_revision'
        ? 'No pudimos confirmarlo automáticamente. Quedó en cola de revisión manual — te avisaremos cuando tu institución lo revise.'
        : 'La verificación no fue aprobada.';

  return (
    <View style={styles.centered}>
      {icon}
      <Text variant="h1" style={[styles.heroText, { marginTop: spacing[4], textAlign: 'center' }]}>
        {message}
      </Text>
      {result.porcentaje_similitud !== null ? (
        <Text variant="caption" style={[styles.heroTextSecondary, { marginTop: spacing[2] }]}>
          Similitud detectada: {result.porcentaje_similitud}%
        </Text>
      ) : null}
      <Button
        title="Volver al perfil"
        onPress={() => router.replace('/(student)/profile')}
        style={{ marginTop: spacing[6], alignSelf: 'stretch' }}
      />
    </View>
  );
}

export default function VerifyDocumentScreen() {
  const accessToken = useAuthStore((state) => state.accessToken);
  const [permission, requestPermission] = useCameraPermissions();
  const cameraRef = useRef<CameraView>(null);
  const [photo, setPhoto] = useState<CapturedPhoto | null>(null);
  const [tipoDocumento, setTipoDocumento] = useState<TipoDocumento>('carnet_universitario');
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [result, setResult] = useState<DocumentVerificationPublic | null>(null);

  if (result) {
    return (
      <View style={styles.container}>
        <ResultView result={result} />
      </View>
    );
  }

  if (!permission) {
    return <View style={styles.container} />;
  }

  if (!permission.granted) {
    return (
      <View style={[styles.container, styles.centered]}>
        <ScanLine size={40} strokeWidth={1.5} color={colors.heroTextPrimary} />
        <Text variant="h1" style={[styles.heroText, { marginTop: spacing[4], textAlign: 'center' }]}>
          Necesitamos acceso a tu cámara
        </Text>
        <Text
          variant="body"
          style={[styles.heroTextSecondary, { marginTop: spacing[2], textAlign: 'center' }]}
        >
          Para escanear tu carné o DNI y verificar tu identidad.
        </Text>
        <Button
          title="Dar permiso"
          onPress={requestPermission}
          style={{ marginTop: spacing[5], alignSelf: 'stretch' }}
        />
      </View>
    );
  }

  const takePhoto = async () => {
    const picture = await cameraRef.current?.takePictureAsync({ quality: 0.6 });
    if (picture) setPhoto({ uri: picture.uri });
  };

  const onSubmit = async () => {
    if (!photo || !accessToken) return;
    setSubmitting(true);
    setError(null);
    try {
      const response = await submitDocumentVerification(
        tipoDocumento,
        { uri: photo.uri, name: 'documento.jpg', type: 'image/jpeg' },
        accessToken
      );
      setResult(response);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'No se pudo enviar el documento.');
    } finally {
      setSubmitting(false);
    }
  };

  if (photo) {
    return (
      <View style={styles.container}>
        <Image source={{ uri: photo.uri }} style={StyleSheet.absoluteFill} resizeMode="cover" />
        <View style={styles.previewOverlay}>
          <Text variant="h2" style={styles.heroText}>
            Tipo de documento
          </Text>
          <View style={styles.chipsRow}>
            {TIPO_OPTIONS.map((option) => (
              <Pressable
                key={option.value}
                onPress={() => setTipoDocumento(option.value)}
                style={[styles.chip, tipoDocumento === option.value ? styles.chipActive : null]}
              >
                <Text
                  variant="caption"
                  style={
                    tipoDocumento === option.value ? styles.chipTextActive : styles.chipText
                  }
                >
                  {option.label}
                </Text>
              </Pressable>
            ))}
          </View>
          {error ? (
            <Text variant="body" style={{ color: colors.danger, marginBottom: spacing[3] }}>
              {error}
            </Text>
          ) : null}
          <Button title="Enviar" onPress={onSubmit} loading={submitting} />
          <Button
            title="Volver a tomar"
            variant="ghost"
            onPress={() => setPhoto(null)}
            style={{ marginTop: spacing[3] }}
          />
        </View>
      </View>
    );
  }

  return (
    <View style={styles.container}>
      <CameraView ref={cameraRef} style={StyleSheet.absoluteFill} facing="back" />
      <View style={styles.captureBar}>
        <Pressable onPress={takePhoto} style={styles.captureButton} />
      </View>
      <Text variant="caption" style={styles.hint}>
        Encuadra tu carné o DNI y toca el botón para capturar.
      </Text>
    </View>
  );
}

const styles = StyleSheet.create({
  container: {
    flex: 1,
    backgroundColor: colors.heroBg,
  },
  centered: {
    alignItems: 'center',
    justifyContent: 'center',
    padding: spacing[6],
  },
  heroText: {
    color: colors.heroTextPrimary,
  },
  heroTextSecondary: {
    color: colors.heroTextSecondary,
  },
  captureBar: {
    position: 'absolute',
    bottom: spacing[7],
    alignSelf: 'center',
  },
  captureButton: {
    width: 72,
    height: 72,
    borderRadius: radius.pill,
    backgroundColor: colors.accent500,
    borderWidth: 4,
    borderColor: '#FFFFFF',
    alignItems: 'center',
    justifyContent: 'center',
  },
  hint: {
    position: 'absolute',
    top: spacing[6],
    alignSelf: 'center',
    color: colors.heroTextPrimary,
    backgroundColor: 'rgba(0,0,0,0.4)',
    paddingHorizontal: spacing[4],
    paddingVertical: spacing[2],
    borderRadius: radius.pill,
  },
  previewOverlay: {
    position: 'absolute',
    bottom: 0,
    left: 0,
    right: 0,
    backgroundColor: colors.heroSurface,
    borderTopLeftRadius: radius.xl,
    borderTopRightRadius: radius.xl,
    padding: spacing[5],
  },
  chipsRow: {
    flexDirection: 'row',
    flexWrap: 'wrap',
    gap: spacing[2],
    marginVertical: spacing[3],
  },
  chip: {
    paddingVertical: spacing[2],
    paddingHorizontal: spacing[4],
    borderRadius: radius.pill,
    borderWidth: 1,
    borderColor: colors.heroDivider,
  },
  chipActive: {
    backgroundColor: colors.accent500,
    borderColor: colors.accent500,
  },
  chipText: {
    color: colors.heroTextSecondary,
  },
  chipTextActive: {
    color: '#FFFFFF',
  },
});
