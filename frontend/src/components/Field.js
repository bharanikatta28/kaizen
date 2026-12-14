import { useMemo, useState } from 'react';
import { View, Text, TextInput, Pressable, StyleSheet } from 'react-native';
import { useTheme } from '../Themecontext';

export default function Field({ label, secure, style, ...props }) {
  const { colors, radius, type } = useTheme();
  const [focused, setFocused] = useState(false);
  const [hidden, setHidden] = useState(!!secure);
  const styles = useMemo(
    () =>
      StyleSheet.create({
        box: {
          flexDirection: 'row', alignItems: 'center', backgroundColor: colors.surface, borderWidth: 1.5,
          borderColor: colors.border, borderRadius: radius.md, paddingHorizontal: 16, height: 56,
        },
        focused: { borderColor: colors.violet, backgroundColor: colors.surfaceAlt },
        input: { flex: 1, color: colors.text, fontSize: 16, height: '100%' },
        toggle: { color: colors.violetBright, fontWeight: '600', marginLeft: 12 },
      }),
    [colors, radius]
  );

  return (
    <View style={[{ marginBottom: 16 }, style]}>
      <Text style={[type.label, { marginBottom: 8 }]}>{label}</Text>
      <View style={[styles.box, focused && styles.focused]}>
        <TextInput
          autoCapitalize="none"
          autoCorrect={false}
          {...props}
          secureTextEntry={hidden}
          placeholderTextColor={colors.muted}
          selectionColor={colors.violetBright}
          onFocus={() => setFocused(true)}
          onBlur={() => setFocused(false)}
          style={styles.input}
        />
        {secure && (
          <Pressable onPress={() => setHidden((h) => !h)} hitSlop={10}>
            <Text style={styles.toggle}>{hidden ? 'Show' : 'Hide'}</Text>
          </Pressable>
        )}
      </View>
    </View>
  );
}