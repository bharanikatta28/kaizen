import { useEffect, useRef } from 'react';
import { View, Text, Animated, Easing, StyleSheet } from 'react-native';
import Screen from '../components/Screen';
import Button from '../components/Button';
import { colors, type } from '../theme';

function Ring({ size, delay }) {
  const pulse = useRef(new Animated.Value(0)).current;

  useEffect(() => {
    const loop = Animated.loop(
      Animated.sequence([
        Animated.delay(delay),
        Animated.timing(pulse, { toValue: 1, duration: 2600, easing: Easing.out(Easing.quad), useNativeDriver: true }),
        Animated.timing(pulse, { toValue: 0, duration: 0, useNativeDriver: true }),
      ])
    );
    loop.start();
    return () => loop.stop();
  }, [delay, pulse]);

  return (
    <Animated.View
      style={[
        styles.ring,
        {
          width: size,
          height: size,
          borderRadius: size / 2,
          opacity: pulse.interpolate({ inputRange: [0, 1], outputRange: [0.7, 0] }),
          transform: [{ scale: pulse.interpolate({ inputRange: [0, 1], outputRange: [0.55, 1.15] }) }],
        },
      ]}
    />
  );
}

export default function WelcomeScreen({ navigation }) {
  return (
    <Screen>
      <View style={styles.hero}>
        <Ring size={300} delay={0} />
        <Ring size={300} delay={870} />
        <Ring size={300} delay={1740} />
        <View style={styles.orb}>
          <Text style={styles.orbIcon}>🎙️</Text>
        </View>
      </View>

      <View style={styles.copy}>
        <Text style={type.display}>Practice interviews that talk back.</Text>
        <Text style={[type.body, { marginTop: 14 }]}>
          Answer real questions for your target role and get scored feedback on every skill.
        </Text>
      </View>

      <Button title="Get started" onPress={() => navigation.navigate('Auth')} />
    </Screen>
  );
}

const styles = StyleSheet.create({
  hero: { flex: 1, alignItems: 'center', justifyContent: 'center' },
  ring: { position: 'absolute', borderWidth: 2, borderColor: colors.violet },
  orb: {
    width: 120,
    height: 120,
    borderRadius: 60,
    backgroundColor: colors.violetDeep,
    alignItems: 'center',
    justifyContent: 'center',
    shadowColor: colors.violet,
    shadowOpacity: 0.9,
    shadowRadius: 40,
    shadowOffset: { width: 0, height: 0 },
    elevation: 16,
  },
  orbIcon: { fontSize: 46 },
  copy: { paddingBottom: 32 },
});