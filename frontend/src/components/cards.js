import { View } from 'react-native';
import { useTheme } from '../Themecontext';

export default function Card({ children, style }) {
  const { colors, radius } = useTheme();
  return (
    <View
      style={[
        {
          backgroundColor: colors.surface, borderRadius: radius.lg, borderWidth: 1, borderColor: colors.border,
          borderTopColor: colors.edgeA, borderLeftColor: colors.edgeA,
          borderRightColor: colors.edgeB, borderBottomColor: colors.edgeB, padding: 16,
        },
        style,
      ]}
    >
      {children}
    </View>
  );
}