import { View, Text, Pressable } from 'react-native';
import { useSafeAreaInsets } from 'react-native-safe-area-context';
import { useAuth } from '../AuthContext';
import { useTheme } from '../Themecontext';
import GradientFill from './GradientFill';

const TITLES = { Home: 'AI Interview Coach', History: 'History', Settings: 'Settings' };

export default function AppHeader({ route, navigation }) {
  const { colors } = useTheme();
  const { username } = useAuth();
  const insets = useSafeAreaInsets();
  const isHome = route.name === 'Home';
  const initial = String(username || '?').charAt(0).toUpperCase();
  const neon = colors.glow !== 'transparent';

  return (
    <View
      style={{
        paddingTop: insets.top + 10, paddingBottom: 14, paddingHorizontal: 20, backgroundColor: colors.surface,
        flexDirection: 'row', alignItems: 'center',
      }}
    >
      <View
        style={{
          width: 38, height: 38, borderRadius: 19, backgroundColor: colors.violetDeep, borderWidth: 1.5,
          borderColor: colors.violet, alignItems: 'center', justifyContent: 'center', marginRight: 12,
          shadowColor: colors.violet, shadowOpacity: neon ? 0.8 : 0, shadowRadius: 8, shadowOffset: { width: 0, height: 0 },
        }}
      >
        <Text style={{ fontSize: 18 }}>🎙️</Text>
      </View>

      <View style={{ flex: 1 }}>
        <Text
          style={{
            color: colors.text, fontSize: 18, fontWeight: '800',
            textShadowColor: colors.glow, textShadowOffset: { width: 0, height: 0 }, textShadowRadius: 10,
          }}
          numberOfLines={1}
        >
          {TITLES[route.name] || route.name}
        </Text>
        {isHome && <Text style={{ color: colors.muted, fontSize: 12, marginTop: 1 }}>Practice smarter, interview better</Text>}
      </View>

      <Pressable
        onPress={() => navigation.navigate('Settings')}
        hitSlop={10}
        style={{
          width: 38, height: 38, borderRadius: 19, backgroundColor: colors.gradient[2], overflow: 'hidden',
          alignItems: 'center', justifyContent: 'center',
        }}
      >
        <GradientFill stops={colors.gradient} steps={16} />
        <Text style={{ color: colors.onPrimary, fontWeight: '800', fontSize: 16 }}>{initial}</Text>
      </Pressable>

      {/* cyan -> orange line under the header */}
      <View style={{ position: 'absolute', left: 0, right: 0, bottom: 0, height: 2, overflow: 'hidden' }}>
        <GradientFill stops={colors.gradient} />
      </View>
    </View>
  );
}