import { createContext, useContext, useMemo } from 'react';
import { palettes, makeType, radius } from './theme';

const ThemeContext = createContext({
  mode: 'dark',
  colors: palettes.dark,
  type: makeType(palettes.dark),
  radius,
  setMode: () => {},
});

export function ThemeProvider({ mode, setMode, children }) {
  const value = useMemo(() => {
    const colors = palettes[mode] || palettes.dark;
    return { mode, colors, type: makeType(colors), radius, setMode };
  }, [mode, setMode]);
  return <ThemeContext.Provider value={value}>{children}</ThemeContext.Provider>;
}

export const useTheme = () => useContext(ThemeContext);