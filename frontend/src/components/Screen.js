import { View } from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';
import { useTheme } from '../Themecontext';


export default function Screen({ children, style, edges }) {
  const { colors } = useTheme();
  return (
    <SafeAreaView edges={edges} style={{ flex: 1, backgroundColor: colors.bg }}>
      <View style={[{ flex: 1, paddingHorizontal: 24, paddingBottom: 16 }, style]}>{children}</View>
    </SafeAreaView>
  );
}