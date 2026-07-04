import { useLocalSearchParams, useRouter } from 'expo-router';
import { useEffect, useState } from 'react';
import { Pressable, ScrollView, StyleSheet, Switch, View } from 'react-native';

import { Button } from '../../../components/ui/Button';
import { Text } from '../../../components/ui/Text';
import { TextField } from '../../../components/ui/TextField';
import { ApiError, createEvent, getEvent, updateEvent } from '../../../services/api';
import { useAuthStore } from '../../../store/authStore';
import { colors, radius, spacing } from '../../../theme/tokens';
import type { CategoriaEvento, Modalidad, Visibilidad } from '../../../types/event';

const CATEGORIAS: { value: CategoriaEvento; label: string }[] = [
  { value: 'conferencia', label: 'Conferencia' },
  { value: 'seminario', label: 'Seminario' },
  { value: 'taller', label: 'Taller' },
  { value: 'hackathon', label: 'Hackathon' },
  { value: 'reunion_rama_estudiantil', label: 'Reunión de rama' },
  { value: 'evento_interuniversitario', label: 'Interuniversitario' },
  { value: 'otro', label: 'Otro' },
];

const MODALIDADES: { value: Modalidad; label: string }[] = [
  { value: 'presencial', label: 'Presencial' },
  { value: 'virtual', label: 'Virtual' },
  { value: 'hibrido', label: 'Híbrido' },
];

const VISIBILIDADES: { value: Visibilidad; label: string }[] = [
  { value: 'privado', label: 'Privado (solo mi institución)' },
  { value: 'publico', label: 'Público' },
];

function ChipGroup<T extends string>({
  options,
  value,
  onChange,
}: {
  options: { value: T; label: string }[];
  value: T;
  onChange: (v: T) => void;
}) {
  return (
    <View style={styles.chipsRow}>
      {options.map((option) => {
        const active = value === option.value;
        return (
          <Pressable
            key={option.value}
            onPress={() => onChange(option.value)}
            style={[styles.chip, active ? styles.chipActive : null]}
          >
            <Text variant="caption" style={active ? styles.chipTextActive : styles.chipText}>
              {option.label}
            </Text>
          </Pressable>
        );
      })}
    </View>
  );
}

export default function CreateEventScreen() {
  const { eventId } = useLocalSearchParams<{ eventId?: string }>();
  const isEditing = !!eventId;
  const router = useRouter();
  const accessToken = useAuthStore((state) => state.accessToken);

  const [step, setStep] = useState(0);
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);
  const [loaded, setLoaded] = useState(!isEditing);

  const [titulo, setTitulo] = useState('');
  const [descripcion, setDescripcion] = useState('');
  const [categoria, setCategoria] = useState<CategoriaEvento>('conferencia');
  const [fechaInicio, setFechaInicio] = useState('');
  const [fechaFin, setFechaFin] = useState('');

  const [modalidad, setModalidad] = useState<Modalidad>('presencial');
  const [ciudad, setCiudad] = useState('');
  const [direccion, setDireccion] = useState('');
  const [linkVirtual, setLinkVirtual] = useState('');
  const [visibilidad, setVisibilidad] = useState<Visibilidad>('privado');

  const [cupoMaximo, setCupoMaximo] = useState('');
  const [requiereVerificacion, setRequiereVerificacion] = useState(false);
  const [esPagado, setEsPagado] = useState(false);
  const [precio, setPrecio] = useState('');
  const [moneda, setMoneda] = useState('PEN');

  useEffect(() => {
    if (!isEditing || !accessToken) return;
    getEvent(eventId, accessToken).then((event) => {
      setTitulo(event.titulo);
      setDescripcion(event.descripcion);
      setCategoria(event.categoria);
      setFechaInicio(event.fecha_hora_inicio.slice(0, 16));
      setFechaFin(event.fecha_hora_fin.slice(0, 16));
      setModalidad(event.modalidad);
      setCiudad(event.ubicacion.ciudad ?? '');
      setDireccion(event.ubicacion.direccion ?? '');
      setLinkVirtual(event.link_virtual ?? '');
      setVisibilidad(event.visibilidad);
      setCupoMaximo(event.cupo_maximo?.toString() ?? '');
      setRequiereVerificacion(event.requiere_verificacion_documento);
      setEsPagado(event.es_pagado);
      setPrecio(event.precio_simulado?.toString() ?? '');
      setMoneda(event.moneda ?? 'PEN');
      setLoaded(true);
    });
  }, [isEditing, eventId, accessToken]);

  const onSubmit = async () => {
    if (!accessToken) return;
    setError(null);
    setSubmitting(true);
    try {
      const payload = {
        titulo,
        descripcion,
        categoria,
        modalidad,
        ubicacion: {
          ciudad: ciudad || null,
          direccion: direccion || null,
        },
        link_virtual: linkVirtual || null,
        fecha_hora_inicio: new Date(fechaInicio).toISOString(),
        fecha_hora_fin: new Date(fechaFin).toISOString(),
        cupo_maximo: cupoMaximo ? Number(cupoMaximo) : null,
        visibilidad,
        requiere_verificacion_documento: requiereVerificacion,
        es_pagado: esPagado,
        precio_simulado: esPagado && precio ? Number(precio) : null,
        moneda: esPagado ? moneda : null,
      };

      if (isEditing) {
        await updateEvent(eventId, payload, accessToken);
      } else {
        await createEvent(payload, accessToken);
      }
      router.replace('/(institution)/dashboard');
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'No se pudo guardar el evento.');
    } finally {
      setSubmitting(false);
    }
  };

  if (!loaded) {
    return (
      <View style={[styles.flex, styles.centered]}>
        <Text variant="body" style={styles.appTextSecondary}>
          Cargando evento...
        </Text>
      </View>
    );
  }

  return (
    <ScrollView style={styles.flex} contentContainerStyle={styles.container}>
      <Text variant="h1" style={styles.appText}>
        {isEditing ? 'Editar evento' : 'Crear evento'}
      </Text>
      <Text variant="caption" style={[styles.appTextSecondary, { marginBottom: spacing[4] }]}>
        Paso {step + 1} de 3
      </Text>

      {step === 0 ? (
        <View>
          <TextField theme="app" label="Título" value={titulo} onChangeText={setTitulo} />
          <TextField
            theme="app"
            label="Descripción"
            value={descripcion}
            onChangeText={setDescripcion}
            multiline
          />
          <Text variant="caption" style={[styles.appTextSecondary, { marginBottom: spacing[2] }]}>
            Categoría
          </Text>
          <ChipGroup options={CATEGORIAS} value={categoria} onChange={setCategoria} />
          <TextField
            theme="app"
            label="Fecha y hora de inicio"
            placeholder="2026-08-15T18:00"
            value={fechaInicio}
            onChangeText={setFechaInicio}
          />
          <TextField
            theme="app"
            label="Fecha y hora de fin"
            placeholder="2026-08-15T20:00"
            value={fechaFin}
            onChangeText={setFechaFin}
          />
        </View>
      ) : null}

      {step === 1 ? (
        <View>
          <Text variant="caption" style={[styles.appTextSecondary, { marginBottom: spacing[2] }]}>
            Modalidad
          </Text>
          <ChipGroup options={MODALIDADES} value={modalidad} onChange={setModalidad} />
          {modalidad !== 'virtual' ? (
            <>
              <TextField theme="app" label="Ciudad" value={ciudad} onChangeText={setCiudad} />
              <TextField
                theme="app"
                label="Dirección"
                value={direccion}
                onChangeText={setDireccion}
              />
            </>
          ) : null}
          {modalidad !== 'presencial' ? (
            <TextField
              theme="app"
              label="Link virtual"
              value={linkVirtual}
              onChangeText={setLinkVirtual}
              autoCapitalize="none"
            />
          ) : null}
          <Text variant="caption" style={[styles.appTextSecondary, { marginBottom: spacing[2] }]}>
            Visibilidad
          </Text>
          <ChipGroup options={VISIBILIDADES} value={visibilidad} onChange={setVisibilidad} />
        </View>
      ) : null}

      {step === 2 ? (
        <View>
          <TextField
            theme="app"
            label="Cupo máximo (vacío = sin límite)"
            value={cupoMaximo}
            onChangeText={setCupoMaximo}
            keyboardType="number-pad"
          />
          <View style={styles.switchRow}>
            <Text variant="body" style={styles.appText}>
              Requiere documento verificado
            </Text>
            <Switch value={requiereVerificacion} onValueChange={setRequiereVerificacion} />
          </View>
          <View style={styles.switchRow}>
            <Text variant="body" style={styles.appText}>
              Evento pagado (simulado)
            </Text>
            <Switch value={esPagado} onValueChange={setEsPagado} />
          </View>
          {esPagado ? (
            <>
              <TextField
                theme="app"
                label="Precio simulado"
                value={precio}
                onChangeText={setPrecio}
                keyboardType="decimal-pad"
              />
              <TextField theme="app" label="Moneda" value={moneda} onChangeText={setMoneda} />
            </>
          ) : null}
        </View>
      ) : null}

      {error ? (
        <Text variant="body" style={{ color: colors.danger, marginTop: spacing[3] }}>
          {error}
        </Text>
      ) : null}

      <View style={styles.navRow}>
        {step > 0 ? (
          <Button theme="app" variant="ghost" title="Atrás" onPress={() => setStep(step - 1)} />
        ) : null}
        {step < 2 ? (
          <Button theme="app" title="Siguiente" onPress={() => setStep(step + 1)} />
        ) : (
          <Button
            theme="app"
            title={isEditing ? 'Guardar cambios' : 'Crear borrador'}
            onPress={onSubmit}
            loading={submitting}
          />
        )}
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
  container: {
    padding: spacing[5],
    paddingTop: spacing[7],
    paddingBottom: spacing[7],
  },
  appText: {
    color: colors.appTextPrimary,
  },
  appTextSecondary: {
    color: colors.appTextSecondary,
  },
  chipsRow: {
    flexDirection: 'row',
    flexWrap: 'wrap',
    gap: spacing[2],
    marginBottom: spacing[4],
  },
  chip: {
    paddingVertical: spacing[2],
    paddingHorizontal: spacing[4],
    borderRadius: radius.pill,
    borderWidth: 1,
    borderColor: colors.appBorder,
  },
  chipActive: {
    backgroundColor: colors.accent500,
    borderColor: colors.accent500,
  },
  chipText: {
    color: colors.appTextSecondary,
  },
  chipTextActive: {
    color: '#FFFFFF',
  },
  switchRow: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    marginBottom: spacing[4],
  },
  navRow: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    marginTop: spacing[6],
    gap: spacing[3],
  },
});
