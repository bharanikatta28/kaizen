
export const scoreColor = (s, colors) =>
  s == null ? colors.muted : s >= 7 ? colors.success : s >= 4 ? colors.warn : colors.danger;