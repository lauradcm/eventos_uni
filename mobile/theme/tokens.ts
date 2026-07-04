// Design tokens — ver DESIGN.md sección 12. Consumir desde acá, no hardcodear valores.

export const colors = {
  accent500: '#FF4438',
  accent600: '#E6362C',
  accent100: '#FFE3E0',

  heroBg: '#0B0A0A',
  heroSurface: '#17110F',
  heroTextPrimary: '#FFFFFF',
  heroTextSecondary: '#B9B0AD',
  heroDivider: '#2A2220',

  appBg: '#F7F6F5',
  appSurface: '#FFFFFF',
  appTextPrimary: '#17110F',
  appTextSecondary: '#6F6663',
  appBorder: '#ECE8E6',
  appDisabled: '#C9C3C1',

  success: '#1FAA5F',
  warning: '#F5A623',
  danger: '#E5484D',
  info: '#3B82F6',
} as const;

export const radius = { sm: 10, md: 16, lg: 24, xl: 32, pill: 999 } as const;

export const spacing = { 1: 4, 2: 8, 3: 12, 4: 16, 5: 24, 6: 32, 7: 48 } as const;

// Nombres de fuente tal como los expone @expo-google-fonts/{sora,inter} vía useFonts.
export const typography = {
  display: { fontFamily: 'Sora_700Bold', fontSize: 34, lineHeight: 40 },
  h1: { fontFamily: 'Sora_700Bold', fontSize: 24, lineHeight: 30 },
  h2: { fontFamily: 'Sora_600SemiBold', fontSize: 18, lineHeight: 24 },
  body: { fontFamily: 'Inter_400Regular', fontSize: 15, lineHeight: 22 },
  bodyStrong: { fontFamily: 'Inter_600SemiBold', fontSize: 15, lineHeight: 22 },
  caption: { fontFamily: 'Inter_500Medium', fontSize: 12, lineHeight: 16 },
  button: { fontFamily: 'Inter_600SemiBold', fontSize: 15, lineHeight: 20 },
} as const;

export const elevation = {
  card: {
    shadowColor: 'rgba(20, 10, 10, 1)',
    shadowOpacity: 0.08,
    shadowOffset: { width: 0, height: 8 },
    shadowRadius: 24,
    elevation: 4,
  },
  floatingNav: {
    shadowColor: '#000',
    shadowOpacity: 0.35,
    shadowOffset: { width: 0, height: 10 },
    shadowRadius: 30,
    elevation: 8,
  },
} as const;
