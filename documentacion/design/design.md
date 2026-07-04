# Sistema de diseño visual — UniEventos

> [← Volver al índice de documentación](../README.md)

> Este documento traduce la referencia visual proporcionada (estilo oscuro/coral tipo app de eventos "nightlife") al lenguaje de diseño de **UniEventos**, aplicado a las pantallas ya definidas en [`product.md`](../product/product.md) (sección 6). Es la fuente de verdad para look & feel; `product.md` sigue siendo la fuente de verdad funcional.
> Debe leerse junto con [`CLAUDE.md`](../../CLAUDE.md) (stack: React Native + Expo) — los tokens de aquí se implementan como theme, y ya están reflejados en `mobile/theme/tokens.ts`.

---


## 1. Principios de diseño

1. **Contraste dramático en momentos "hero"**: pantallas de bienvenida y detalle de evento usan fondo oscuro casi negro con una imagen de fondo y degradado hacia un acento coral/rojo — generan sensación de "evento en vivo", energía.
2. **Claridad funcional en pantallas de gestión**: dashboards, listas, formularios y paneles de institución usan fondo claro, tipografía oscura, mucho aire — priorizan la lectura de datos (listas de asistentes, agenda) sobre el impacto visual.
3. **Un solo acento de color** (coral/rojo) que aparece consistentemente en botones primarios, badges de estado, elementos activos de navegación y elementos "en vivo" (ej. "Going NOW", código de asistencia activo).
4. **Tarjetas como unidad base**: casi todo (eventos, notificaciones, staff, reseñas) se representa como card con esquinas muy redondeadas (estética "soft").
5. **Navegación inferior flotante tipo píldora** para los roles de usuario final (estudiante/público); los roles de institución usan un header superior con menú + campana + avatar, ya que gestionan más información y necesitan más jerarquía (tabs, filtros).

---

## 2. Modos de tema por tipo de pantalla

A diferencia de un dark-mode/light-mode que el usuario activa, aquí el tema depende **del tipo de pantalla** (como en la referencia, donde conviven ambos estilos):

| Tema | Dónde se usa |
|---|---|
| **Tema Hero (oscuro)** | Onboarding, Splash, Login/Registro, Header de Detalle de Evento (la parte con imagen), pantalla de "código de asistencia activo" (para destacar que está en vivo) |
| **Tema Claro (app)** | Home/Feed, Mapa (UI superpuesta), Agenda institucional, Lista de asistentes, Calendario personal, Perfil, Configuración, Reportes, todas las pantallas de institución y super-admin |

> Nota técnica: implementar como dos objetos de theme (`heroTheme`, `appTheme`) en vez de un dark-mode global, para no complicar el toggle de accesibilidad del sistema operativo más adelante.

---

## 3. Paleta de colores (design tokens)

### 3.1 Acento de marca
```
--color-accent-500: #FF4438;   /* coral-rojo principal — botones primarios, activo en nav, badges "en vivo" */
--color-accent-600: #E6362C;   /* hover/pressed */
--color-accent-100: #FFE3E0;   /* fondo suave para chips/badges secundarios sobre tema claro */
--color-accent-gradient: linear-gradient(180deg, rgba(20,10,10,0) 0%, rgba(20,10,10,0.85) 55%, #150806 100%);
                                /* overlay sobre imágenes hero, de transparente a casi-negro con tinte rojo */
```

### 3.2 Tema Hero (oscuro)
```
--hero-bg: #0B0A0A;
--hero-surface: #17110F;        /* tarjetas flotantes sobre el hero, ej. la sheet de "Boomtown Fair" */
--hero-text-primary: #FFFFFF;
--hero-text-secondary: #B9B0AD; /* subtítulos, fechas, metadatos sobre fondo oscuro */
--hero-divider: #2A2220;
```

### 3.3 Tema Claro (app)
```
--app-bg: #F7F6F5;
--app-surface: #FFFFFF;         /* cards */
--app-text-primary: #17110F;
--app-text-secondary: #6F6663;
--app-border: #ECE8E6;
--app-disabled: #C9C3C1;
```

### 3.4 Semánticos (ambos temas)
```
--color-success: #1FAA5F;   /* asistió / aprobado / confirmado */
--color-warning: #F5A623;   /* pendiente de revisión / en espera */
--color-danger:  #E5484D;   /* cancelado / rechazado / error */
--color-info:    #3B82F6;   /* virtual / enlaces */
```

### 3.5 Badges de estado (mapeo directo a [`database.md`](../architecture/database.md))
| Badge visual | Estado del sistema | Color |
|---|---|---|
| `PREMIUM` / `DESTACADO` | evento promovido (futuro) | accent-500 sólido, texto blanco |
| `VIP` / `PAGADO` | `es_pagado = true` | negro sólido (`hero-bg`), texto blanco |
| `Going NOW` / `EN CURSO` | `estado = en_curso` | accent-500 texto, punto pulsante coral |
| `BORRADOR` | `estado = borrador` | gris (`app-disabled`) fondo, texto `app-text-secondary` |
| `CANCELADO` | `estado = cancelado` | `color-danger` suave (10% opacidad) fondo, texto `color-danger` |
| `EN ESPERA` | `estado_inscripcion = en_espera` | `color-warning` suave fondo |

---

## 4. Tipografía

- **Familia recomendada:** `Sora` (headings, bold, geométrica — da el look grande/redondeado de "Hey ready for Tonight?") + `Inter` (body/UI, alta legibilidad en listas y datos).
- Cargar ambas vía `expo-font` / `@expo-google-fonts/sora` y `@expo-google-fonts/inter`.

| Token | Fuente | Peso | Tamaño | Uso |
|---|---|---|---|---|
| `display` | Sora | 700 | 34px / línea 40px | Titulares hero ("Hey ready for Tonight?", nombre de evento en detalle) |
| `h1` | Sora | 700 | 24px / 30px | Títulos de sección, nombre de evento en cards grandes |
| `h2` | Sora | 600 | 18px / 24px | Subtítulos, nombre en cards medianas |
| `body` | Inter | 400 | 15px / 22px | Texto general, descripciones |
| `body-strong` | Inter | 600 | 15px / 22px | Metadatos importantes (fecha, cupo) |
| `caption` | Inter | 500 | 12px / 16px | Etiquetas de badges, timestamps, contadores ("Upcoming", "New") |
| `button` | Inter | 600 | 15px / 20px | Texto de botones |

---

## 5. Espaciado, radios y elevación

```
--space-1: 4px
--space-2: 8px
--space-3: 12px
--space-4: 16px
--space-5: 24px
--space-6: 32px
--space-7: 48px

--radius-sm: 10px     /* chips, badges */
--radius-md: 16px     /* botones, inputs */
--radius-lg: 24px     /* cards de evento */
--radius-xl: 32px     /* sheets flotantes tipo la de "Boomtown Fair", modales */
--radius-pill: 999px  /* bottom nav, botones primarios grandes, tabs activos */

--elevation-card: 0px 8px 24px rgba(20, 10, 10, 0.08)   /* sobre tema claro */
--elevation-floating-nav: 0px 10px 30px rgba(0,0,0,0.35) /* nav flotante sobre tema hero */
```

Grid base: **8pt**. Márgenes laterales de pantalla: `24px` (`--space-5`) en móvil.

---

## 6. Navegación

### 6.1 Bottom Nav — rol Estudiante/Público (tema Hero, "pill" flotante)
Réplica directa del patrón de la referencia: barra flotante en degradado coral, centrada, separada de los bordes, con 4 iconos + estado activo resaltado (círculo blanco/translúcido detrás del ícono activo).

| Posición | Ícono | Sección |
|---|---|---|
| 1 | Casa (home) | Home / Feed de eventos recomendados |
| 2 | Brújula / mapa (reemplaza el ícono "loop" de la referencia) | Mapa de eventos |
| 3 | Calendario (reemplaza el ícono "corazón" de la referencia) | Mi calendario (eventos inscritos) |
| 4 | Persona (perfil) | Perfil / Configuración |

- Fondo: degradado `accent-500 → accent-600`.
- Se muestra flotante sobre **cualquier** pantalla del rol estudiante, incluso las de tema claro (Home, Mapa, Calendario, Perfil) — es el elemento ancla que conecta ambos temas.
- Altura: 64px, márgenes laterales 24px, separación del borde inferior 16px (respetando safe area).
- Badge rojo con punto (sin número, o con número si >9) sobre el ícono de perfil cuando hay notificaciones sin leer — igual que el punto rojo sobre el avatar en la referencia.

### 6.2 Header superior — rol Institución / Super-admin (tema Claro)
Réplica del patrón de la 3ª pantalla de referencia: ícono de menú (☰) a la izquierda, campana de notificaciones + avatar con punto de estado a la derecha.

- Debajo del header: tabs horizontales tipo pill inactivas/underline activa — ej. `Todos · En curso · Pasados · Borradores` para la agenda institucional (equivalente a `All · Now · Past · Draft` de la referencia).
- Botón de acción flotante (FAB) circular coral (`+`) abajo a la derecha para "Crear evento", igual que en la referencia.

---

## 7. Componentes

### 7.1 Event Card (lista, tema claro)
Estructura (de arriba/izq a abajo/der):
- Miniatura de imagen del evento, esquina superior izquierda, `radius-lg`, relación de aspecto ~4:3, con badge superpuesto (`VIP`/`PREMIUM`/ninguno) en esquina superior izquierda de la imagen.
- Stack de avatares superpuestos (asistentes) + contador ("+45") a la izquierda, con etiqueta pequeña arriba tipo "Going NOW" en coral si `estado = en_curso`.
- Título del evento (`h2`).
- Línea de metadatos: ícono de categoría + categoría · ícono reloj + hora (`caption`, color `app-text-secondary`).
- Toda la card es tappable → Detalle de evento.

### 7.2 Event Detail Header (tema Hero)
- Imagen de banner a pantalla completa como fondo, con `--color-accent-gradient` superpuesto de abajo hacia arriba.
- Flecha "volver" arriba izquierda, avatar del usuario arriba derecha con punto de notificación.
- Breadcrumb pequeño (ciudad/campus) sobre el título.
- Título del evento en `display`, blanco, hasta 2 líneas.
- Debajo, "sheet" flotante `hero-surface` con `radius-xl` en las esquinas superiores que contiene: badge de categoría, fecha en formato "2 SEP" grande a la izquierda (número grande + mes abreviado, tal como en la referencia), stack de avatares + "N inscritos · M interesados", botón primario "Inscribirme" (equivalente a "Book"), y debajo secciones "Fecha y hora", "Modalidad y ubicación", "Acerca de", "Formulario de asistencia" (si aplica), "Reseñas".

### 7.3 Home / Resumen (tema Hero, tipo onboarding)
Para el Home del estudiante se reutiliza el patrón de la 1ª pantalla ("Hey ready for Tonight?"):
- Imagen de fondo (foto de un evento destacado o genérica de campus) con overlay degradado.
- Titular grande: *"Hola, [Nombre] ¿listo para tu próximo evento?"*
- Fila de contadores estilo la referencia (`23 Upcoming / 13 New / 7 Active / 53 All`) adaptada a: **Inscritos / Nuevos esta semana / En curso hoy / Total disponibles**.
- Botón primario pill: **"Buscar eventos cerca de mí"** (equivalente a "Find nearest event") → lleva a Mapa.

### 7.4 Botones
- **Primario:** fondo `accent-500`, texto blanco, `radius-pill`, alto 52px, sombra sutil solo sobre tema hero.
- **Secundario/ghost:** borde `app-border`, texto `app-text-primary`, fondo transparente.
- **Destructivo:** fondo `color-danger` (cancelar evento, eliminar cuenta).
- **Botón "Book"/circular oscuro** de la referencia (fondo `hero-bg`, texto blanco) se usa para acciones secundarias dentro del sheet de detalle sobre tema hero (ej. "Compartir").

### 7.5 Badges / Chips
- `radius-sm`, `caption` en mayúsculas, padding `4px 10px`.
- Tabs (`All · Now · Past · Draft`): texto `app-text-secondary`, el activo en `app-text-primary` + subrayado grosor 2px color `accent-500`.

### 7.6 Formularios (registro, crear evento, etc.)
- Inputs con fondo `app-surface`, borde `app-border` 1px, `radius-md`, alto 52px, label flotante o superior en `caption`.
- Estados de error: borde `color-danger` + texto de ayuda en `color-danger` debajo.
- Botones de acción de cámara (verificación de documento) en overlay circular semitransparente sobre el visor de cámara, siguiendo el mismo lenguaje "hero".

### 7.7 Avatares y stacks
- Avatar circular con borde blanco de 2px cuando se superponen (stack de asistentes), tamaño 28px en stacks, 40px individual (header), 64px en perfil.
- Punto de estado (rojo = notificación sin leer / verde = en línea, si se usa a futuro) esquina superior derecha del avatar.

---

## 8. Mapeo pantalla por pantalla (referencia → [`product.md`](../product/product.md) §6)

| Pantalla en `product.md` | Tema | Patrón de referencia aplicado |
|---|---|---|
| Splash / Onboarding | Hero | Pantalla 1 (titular + contadores + CTA) |
| Registro / Login | Hero | Mismo fondo oscuro, formulario en `hero-surface` sheet inferior |
| Verificación de documento (cámara) | Hero | Overlay de cámara oscuro, guía de encuadre coral |
| Home (feed recomendado) | Hero → transición a Claro | Header tipo pantalla 1, listado inferior ya en tarjetas sobre fondo claro |
| Mapa de eventos | Claro (UI flotante) | Pines coral, tarjeta preview inferior tipo bottom-sheet al tocar un pin |
| Detalle de evento | Hero (header) + Claro (contenido scrolleable bajo el sheet) | Pantalla 2 completa |
| Checkout simulado | Claro | Formulario simple, botón primario coral, aviso "Pago simulado - modo demo" |
| Mi calendario | Claro | Lista agrupada por fecha, mismo estilo de card que Home |
| Ingreso de código de asistencia | Hero | Input grande centrado tipo "código de acceso", feedback inmediato con `color-success`/`color-danger` |
| Historial de eventos | Claro | Cards con badge `ASISTIÓ`/`NO ASISTIÓ` |
| Formulario de reseña | Claro | Selector de estrellas coral + textarea |
| Notificaciones | Claro | Lista simple, no leídas con punto coral a la izquierda |
| Perfil / Configuración | Claro | Header con avatar grande, secciones tipo settings de iOS/Android |
| **Dashboard / Agenda institucional** | Claro | Pantalla 3 completa (header + tabs + FAB) |
| Crear/Editar evento (wizard) | Claro | Formulario multi-paso con stepper superior coral |
| Detalle de evento (vista organizador) + tabs de asistentes | Claro | Tabs internas: Todos / Asistieron / No asistieron / En espera |
| Panel de código de asistencia (institución) | Hero | Código gigante centrado en `display`, temporizador circular coral, para proyectarse en pantalla grande durante el evento |
| Gestión de staff | Claro | Lista tipo settings + FAB para invitar |
| Reportes | Claro | Tarjetas de métricas (número grande + label, mismo patrón que los contadores de la pantalla 1) + gráfico simple de barras/línea en coral |
| Super-admin: instituciones pendientes | Claro | Lista de cards con botones Aprobar (accent) / Rechazar (ghost danger) |
| Super-admin: métricas globales | Claro | Mismo patrón de tarjetas de métricas |

---

## 9. Iconografía

- Set recomendado: `lucide-react-native` (línea, consistente, pesos regulares — encaja con los íconos finos de la referencia).
- Grosor de trazo: 1.5px–2px.
- Tamaño estándar: 20px en listas/inputs, 24px en nav y headers.
- Iconos deben ser "outline" en estado inactivo y "filled" o con fondo circular en estado activo (ej. tab activo del bottom nav).

---

## 10. Estados vacíos, carga y error

- **Vacío** (ej. "Aún no tienes eventos inscritos"): ilustración simple lineal en coral sobre fondo claro + texto `body` + CTA primario.
- **Carga:** skeleton loaders con shimmer sobre `app-border`, no spinners genéricos, para las listas de eventos/asistentes.
- **Error de red:** banner superior `color-danger` suave con ícono + botón "Reintentar".
- **Código de asistencia expirado/incorrecto:** feedback inmediato inline (shake + borde `color-danger`), nunca un modal bloqueante.

---

## 11. Accesibilidad

- Contraste mínimo AA: texto blanco sobre `hero-bg`/`hero-surface` cumple; verificar `hero-text-secondary` (#B9B0AD) sobre `hero-bg` (~4.6:1, aceptable para texto ≥14px).
- Tamaño mínimo de zona táctil: 44x44px en todos los botones e íconos interactivos.
- Todos los badges de estado deben llevar también texto (no solo color) para usuarios con daltonismo (ya contemplado en la tabla de la sección 3.5).
- Soportar `Dynamic Type` / escalado de fuente del sistema operativo sin romper layouts (usar `flex` y evitar alturas fijas en contenedores de texto).

---

## 12. Tokens listos para implementación (resumen técnico)

```ts
// theme/tokens.ts
export const colors = {
  accent500: '#FF4438',
  accent600: '#E6362C',
  accent100: '#FFE3E0',
  heroBg: '#0B0A0A',
  heroSurface: '#17110F',
  heroTextPrimary: '#FFFFFF',
  heroTextSecondary: '#B9B0AD',
  appBg: '#F7F6F5',
  appSurface: '#FFFFFF',
  appTextPrimary: '#17110F',
  appTextSecondary: '#6F6663',
  appBorder: '#ECE8E6',
  success: '#1FAA5F',
  warning: '#F5A623',
  danger: '#E5484D',
  info: '#3B82F6',
};

export const radius = { sm: 10, md: 16, lg: 24, xl: 32, pill: 999 };
export const spacing = { 1: 4, 2: 8, 3: 12, 4: 16, 5: 24, 6: 32, 7: 48 };

export const typography = {
  display: { fontFamily: 'Sora_700Bold', fontSize: 34, lineHeight: 40 },
  h1: { fontFamily: 'Sora_700Bold', fontSize: 24, lineHeight: 30 },
  h2: { fontFamily: 'Sora_600SemiBold', fontSize: 18, lineHeight: 24 },
  body: { fontFamily: 'Inter_400Regular', fontSize: 15, lineHeight: 22 },
  bodyStrong: { fontFamily: 'Inter_600SemiBold', fontSize: 15, lineHeight: 22 },
  caption: { fontFamily: 'Inter_500Medium', fontSize: 12, lineHeight: 16 },
  button: { fontFamily: 'Inter_600SemiBold', fontSize: 15, lineHeight: 20 },
};
```
> **Estado real:** estos tokens ya están implementados en `mobile/theme/tokens.ts` (desde la Fase 4/`../roadmap.md`) y son consumidos por todas las pantallas reales del proyecto — no queda ninguna pantalla usando colores/tamaños hardcodeados fuera de este archivo (verificado en la revisión de la Fase 12).