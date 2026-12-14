import { memo, useMemo } from 'react';
import { View, StyleSheet } from 'react-native';


const rgb = (h) => [1, 3, 5].map((i) => parseInt(h.slice(i, i + 2), 16));

function sample(stops, t) {
  const pos = t * (stops.length - 1);
  const i = Math.min(Math.floor(pos), stops.length - 2);
  const k = pos - i;
  const a = rgb(stops[i]);
  const b = rgb(stops[i + 1]);
  const c = a.map((v, j) => Math.round(v + (b[j] - v) * k));
  return `rgb(${c[0]},${c[1]},${c[2]})`;
}

function GradientFill({ stops, steps = 28, vertical = false, style }) {
  const cols = useMemo(
    () => Array.from({ length: steps }, (_, i) => sample(stops, i / (steps - 1))),
    [stops, steps]
  );
  return (
    <View pointerEvents="none" style={[StyleSheet.absoluteFill, { flexDirection: vertical ? 'column' : 'row' }, style]}>
      {cols.map((c, i) => (
        <View key={i} style={{ flex: 1, backgroundColor: c }} />
      ))}
    </View>
  );
}

export default memo(GradientFill);