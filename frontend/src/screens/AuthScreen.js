import { useState } from 'react';
import { View, Text, Pressable, KeyboardAvoidingView, ScrollView, Platform, StyleSheet } from 'react-native';
import Screen from '../components/Screen';
import Field from '../components/Field';
import Button from '../components/Button';
import { loginUser, registerUser } from '../api';
import { useAuth } from '../AuthContext';
import { colors, radius, type } from '../theme';

export default function AuthScreen({ navigation }) {
  const { signIn } = useAuth();
  const [mode, setMode] = useState('login');
  const [username, setUsername] = useState('');
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [error, setError] = useState('');
  const [info, setInfo] = useState('');
  const [loading, setLoading] = useState(false);

  const isLogin = mode === 'login';

  const switchMode = (next) => {
    setMode(next);
    setError('');
    setInfo('');
  };

  const submit = async () => {
    const u = username.trim();
    const e = email.trim();
    if (!u || !password || (!isLogin && !e)) return setError('Fill in all the fields to continue.');

    setError('');
    setInfo('');
    setLoading(true);
    try {
      if (isLogin) {
        const data = await loginUser(u, password);
        await signIn(data.access_token, u);
      } else {
        await registerUser(u, e, password);
        setPassword('');
        setMode('login');
        setInfo('Account created. Log in to continue.');
      }
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  return (
    <Screen>
      <KeyboardAvoidingView style={{ flex: 1 }} behavior={Platform.OS === 'ios' ? 'padding' : undefined}>
        <ScrollView keyboardShouldPersistTaps="handled" contentContainerStyle={{ flexGrow: 1 }}>
          <View style={{ marginTop: 32, marginBottom: 24 }}>
            <Text style={type.title}>{isLogin ? 'Welcome back' : 'Create your account'}</Text>
            <Text style={[type.body, { marginTop: 10 }]}>
              {isLogin ? 'Log in to pick up where you left off.' : 'It takes less than a minute.'}
            </Text>
          </View>

          <View style={styles.tabs}>
            {[
              ['login', 'Log in'],
              ['register', 'Register'],
            ].map(([value, label]) => (
              <Pressable
                key={value}
                onPress={() => switchMode(value)}
                style={[styles.tab, mode === value && styles.tabActive]}
              >
                <Text style={[styles.tabText, mode === value && { color: '#fff' }]}>{label}</Text>
              </Pressable>
            ))}
          </View>

          <Field label="Username" value={username} onChangeText={setUsername} placeholder="your_username" />
          {!isLogin && (
            <Field
              label="Email"
              value={email}
              onChangeText={setEmail}
              placeholder="you@example.com"
              keyboardType="email-address"
            />
          )}
          <Field label="Password" secure value={password} onChangeText={setPassword} placeholder="Your password" />

          {!!info && <Text style={{ color: colors.success, marginBottom: 12 }}>{info}</Text>}
          {!!error && <Text style={{ color: colors.danger, marginBottom: 12, lineHeight: 20 }}>{error}</Text>}

          <View style={{ flex: 1, minHeight: 16 }} />
          <Button title={isLogin ? 'Log in' : 'Create account'} onPress={submit} loading={loading} />

        </ScrollView>
      </KeyboardAvoidingView>
    </Screen>
  );
}

const styles = StyleSheet.create({
  tabs: {
    flexDirection: 'row',
    backgroundColor: colors.surface,
    borderRadius: radius.md,
    padding: 4,
    marginBottom: 24,
    borderWidth: 1,
    borderColor: colors.border,
  },
  tab: { flex: 1, height: 44, alignItems: 'center', justifyContent: 'center', borderRadius: radius.sm },
  tabActive: { backgroundColor: colors.violet },
  tabText: { color: colors.muted, fontWeight: '700', fontSize: 15 },
});