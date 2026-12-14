import { memo, useMemo } from 'react';
import { View, StyleSheet, useWindowDimensions } from 'react-native';
import { useTheme } from '../Themecontext';



const METAL_STOPS = [
  [0, [14, 22, 34]],
  [0.35, [10, 17, 27]],
  [0.6, [8, 13, 21]],
  [1, [4, 7, 11]],
];
const BANDS = 18;

function metalColor(t) {
  for (let i = 0; i < METAL_STOPS.length - 1; i++) {
    const [t0, c0] = METAL_STOPS[i];
    const [t1, c1] = METAL_STOPS[i + 1];
    if (t >= t0 && t <= t1) {
      const k = (t - t0) / (t1 - t0);
      const rgb = c0.map((v, j) => Math.round(v + (c1[j] - v) * k));
      return `rgb(${rgb[0]},${rgb[1]},${rgb[2]})`;
    }
  }
  return 'rgb(4,7,11)';
}


const TRACES = [
  [[0, 9], [14, 9], [14, 15], [32, 15]],
  [[100, 20], [88, 20], [88, 28], [74, 28], [74, 33]],
  [[0, 44], [7, 44], [7, 56], [20, 56]],
  [[100, 58], [91, 58], [91, 70], [80, 70]],
  [[0, 82], [16, 82], [16, 89], [38, 89]],
  [[100, 86], [85, 86], [85, 94], [62, 94]],
  [[30, 0], [30, 5], [46, 5]],
  [[68, 100], [68, 96]],
];

function CircuitBackground() {
  const { colors } = useTheme();
  const { width: W, height: H } = useWindowDimensions();

  const bands = useMemo(
    () => Array.from({ length: BANDS }, (_, i) => metalColor(i / (BANDS - 1))),
    []
  );

  const parts = useMemo(() => {
    const lines = [];
    const nodes = [];
    TRACES.forEach((trace, ti) => {
      const pts = trace.map(([px, py]) => [(px / 100) * W, (py / 100) * H]);
      for (let i = 0; i < pts.length - 1; i++) {
        const [x1, y1] = pts[i];
        const [x2, y2] = pts[i + 1];
        const horizontal = y1 === y2;
        lines.push({
          key: `l${ti}-${i}`,
          right: trace[0][0] === 100,
          left: Math.min(x1, x2),
          top: Math.min(y1, y2),
          width: horizontal ? Math.abs(x2 - x1) : 1.5,
          height: horizontal ? 1.5 : Math.abs(y2 - y1),
        });
      }
      pts.forEach(([x, y], i) => nodes.push({ key: `n${ti}-${i}`, x, y, right: trace[0][0] === 100, hot: i === 0 || i === pts.length - 1 }));
    });
    return { lines, nodes };
  }, [W, H]);

  return (
    <View pointerEvents="none" style={StyleSheet.absoluteFill}>
      <View style={StyleSheet.absoluteFill}>
        {bands.map((c, i) => (
          <View key={i} style={{ flex: 1, backgroundColor: c }} />
        ))}
      </View>

      {parts.lines.map((l) => (
        <View
          key={l.key}
          style={{ position: 'absolute', left: l.left, top: l.top, width: l.width, height: l.height, backgroundColor: l.right ? colors.orange : colors.blue, opacity: l.right ? 0.3 : 0.34 }}
        />
      ))}

      {parts.nodes.map((n) => (
        <View
          key={n.key}
          style={{
            position: 'absolute',
            left: n.x - 4,
            top: n.y - 4,
            width: 8,
            height: 8,
            borderRadius: 4,
            borderWidth: 1.5,
            borderColor: n.hot ? (n.right ? colors.orange : colors.violet) : n.right ? colors.orange : colors.blue,
            backgroundColor: colors.bg,
            opacity: n.hot ? 0.9 : 0.55,
            shadowColor: n.right ? colors.orange : colors.violet,
            shadowOpacity: n.hot ? 0.9 : 0,
            shadowRadius: 6,
            shadowOffset: { width: 0, height: 0 },
          }}
        />
      ))}
    </View>
  );
}

export default memo(CircuitBackground);