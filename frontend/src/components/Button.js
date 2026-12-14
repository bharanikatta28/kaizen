import { useMemo } from 'react';
import { View, Pressable, Text, ActivityIndicator, StyleSheet } from 'react-native';
import { useTheme } from '../Themecontext';
import GradientFill from './GradientFill';

export default function Button({ title, onPress, loading, disabled, variant = 'primary' }) {
  const { colors, radius } = useTheme();
  const styles = useMemo(
    () =>
      StyleSheet.create({
        glow: {
          borderRadius: radius.md, backgroundColor: colors.gradient[1], shadowColor: colors.violet,
          shadowOpacity: 0.6, shadowRadius: 16, shadowOffset: { width: 0, height: 4 }, elevation: 8,
        },
        base: { height: 56, borderRadius: radius.md, alignItems: 'center', justifyContent: 'center', overflow: 'hidden' },
        outline: { borderWidth: 1.5, borderColor: colors.border, backgroundColor: 'transparent' },
        danger: { borderWidth: 1.5, borderColor: colors.danger, backgroundColor: 'transparent' },
        text: { color: colors.onPrimary, fontSize: 17, fontWeight: '700' },
      }),
    [colors, radius]
  );
  const isPrimary = variant === 'primary';
  const isDanger = variant === 'danger';
  const inactive = disabled || loading;
  const textColor = isPrimary ? colors.onPrimary : isDanger ? colors.danger : colors.violetBright;

  const button = (
    <Pressable
      onPress={onPress}
      disabled={inactive}
      accessibilityRole="button"
      style={({ pressed }) => [
        styles.base,
        !isPrimary && (isDanger ? styles.danger : styles.outline),
        pressed && { opacity: 0.85, transform: [{ scale: 0.99 }] },
        inactive && { opacity: 0.5 },
      ]}
    >
      {isPrimary && <GradientFill stops={colors.gradient} />}
      {loading ? <ActivityIndicator color={textColor} /> : <Text style={[styles.text, !isPrimary && { color: textColor }]}>{title}</Text>}
    </Pressable>
  );

  return isPrimary ? <View style={styles.glow}>{button}</View> : button;
}