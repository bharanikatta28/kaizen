import { View, Text, Pressable } from 'react-native';
import { useTheme } from '../Themecontext';


export default function HistoryItem({ item, onPress, onLongPress, onDelete }) {
  const { colors, radius } = useTheme();

  const pct = Number(item && item.score_percent) || 0;
  const ringColor = pct >= 70 ? colors.success : pct >= 40 ? colors.warn : colors.danger;
  const title = item && item.mode === 'resume' ? 'Resume interview' : 'Skills interview';
  const when = item && item.created_at ? new Date(item.created_at).toLocaleString() : '';
  const rating = String((item && item.rating) || '').replace(' Performance', '');

  return (
    <Pressable
      onPress={onPress}
      onLongPress={onLongPress}
      style={{
        flexDirection: 'row', alignItems: 'center', backgroundColor: colors.surface, borderRadius: radius.md,
        borderWidth: 1, borderColor: colors.border, borderTopColor: colors.edgeA, borderLeftColor: colors.edgeA,
        borderRightColor: colors.edgeB, borderBottomColor: colors.edgeB, padding: 14, marginBottom: 10,
      }}
    >
      <View style={{ width: 54, height: 54, borderRadius: 27, borderWidth: 4, borderColor: ringColor, alignItems: 'center', justifyContent: 'center', marginRight: 14 }}>
        <Text style={{ color: colors.text, fontWeight: '800' }}>{pct}%</Text>
      </View>
      <View style={{ flex: 1 }}>
        <Text style={{ color: colors.text, fontWeight: '700', fontSize: 15 }}>{title}</Text>
        <Text style={{ color: colors.muted, fontSize: 12, marginTop: 3 }}>
          {when} · {Number(item && item.answered) || 0}/{Number(item && item.total_questions) || 0} answered
        </Text>
        {!!rating && <Text style={{ color: colors.violetBright, fontSize: 12, fontWeight: '600', marginTop: 3 }}>{rating}</Text>}
      </View>
      {!!onDelete && (
        <Pressable onPress={onDelete} hitSlop={10} style={{ padding: 8 }}>
          <Text style={{ fontSize: 20 }}>🗑️</Text>
        </Pressable>
      )}
    </Pressable>
  );
}