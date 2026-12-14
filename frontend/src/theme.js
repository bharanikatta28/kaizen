// Blue + white. Blue is the only color; white and tinted grays are the surfaces.
// Every key from the original theme is kept so existing components don't break.

const BLUE = { light: '#2563EB', deepLight: '#1D4ED8', dark: '#60A5FA', deepDark: '#3B82F6' };

export const palettes = {
  dark: {
    bg: '#0D1117',
    surface: '#151B24',
    surfaceAlt: '#1C2430',
    border: '#273142',

    violet: BLUE.dark,
    violetBright: BLUE.dark,
    violetDeep: BLUE.deepDark,
    blue: BLUE.dark,
    orange: BLUE.dark,

    text: '#FFFFFF',
    muted: '#9AA7B8',
    danger: '#F87171',
    success: BLUE.dark,
    warn: BLUE.dark,

    onPrimary: '#06152E', // dark text on bright blue buttons
    glow: 'transparent',
    gradient: [BLUE.dark, BLUE.dark, BLUE.dark, BLUE.dark], // solid, no gradient look
    edgeA: '#273142',
    edgeB: '#273142',
  },
  light: {
    bg: '#FFFFFF',
    surface: '#FFFFFF',
    surfaceAlt: '#F3F6FB',
    border: '#DDE4EE',

    violet: BLUE.light,
    violetBright: BLUE.light,
    violetDeep: BLUE.deepLight,
    blue: BLUE.light,
    orange: BLUE.light,

    text: '#0F172A',
    muted: '#5B6678',
    danger: '#D93025',
    success: BLUE.light,
    warn: BLUE.light,

    onPrimary: '#FFFFFF',
    glow: 'transparent',
    gradient: [BLUE.light, BLUE.light, BLUE.light, BLUE.light],
    edgeA: '#DDE4EE',
    edgeB: '#DDE4EE',
  },
};

export const radius = { sm: 8, md: 12, lg: 16 };

export const makeType = (c) => {
  const glow = { textShadowColor: c.glow, textShadowOffset: { width: 0, height: 0 }, textShadowRadius: 0 };
  return {
    display: { fontSize: 28, lineHeight: 34, fontWeight: '700', color: c.text, ...glow },
    title: { fontSize: 20, lineHeight: 26, fontWeight: '600', color: c.text, ...glow },
    body: { fontSize: 14, lineHeight: 20, color: c.muted },
    label: { fontSize: 13, lineHeight: 18, fontWeight: '600', color: c.violetBright },
  };
};

export const colors = palettes.dark;
export const type = makeType(colors);