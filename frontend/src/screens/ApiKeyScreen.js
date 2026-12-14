import { useState } from 'react';
import { Text, Pressable, Linking, KeyboardAvoidingView, ScrollView, Platform, View } from 'react-native';
import Screen from '../components/Screen';
import Field from '../components/Field';
import Button from '../components/Button';
import { validateGoogleKey } from '../api';
import { useAuth } from '../AuthContext';
import { useTheme } from '../Themecontext';


const KEY_PREFIXES = ['AIza', 'AQ.'];


export default function ApiKeyScreen() {
  const { saveApiKey, signOut, username } = useAuth();
  const { colors, type } = useTheme();
  const [key, setKey] = useState('');
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);

  const submit = async () => {
    const trimmed = key.trim();
    if (!trimmed) return setError('Paste your Google API key to continue.');
    if (!KEY_PREFIXES.some((p) => trimmed.startsWith(p))) {
      return setError('Google API keys start with "AIza" or "AQ.". Check what you pasted.');
    }
    setError('');
    setLoading(true);
    const result = await validateGoogleKey(trimmed);
    if (!result.ok) {
      setLoading(false);
      return setError(result.message);
    }
    await saveApiKey(trimmed); 
  };

  return (
    <Screen>
      <KeyboardAvoidingView style={{ flex: 1 }} behavior={Platform.OS === 'ios' ? 'padding' : undefined}>
        <ScrollView keyboardShouldPersistTaps="handled" contentContainerStyle={{ flexGrow: 1 }}>
          <View style={{ marginTop: 48, marginBottom: 32 }}>
            <Text style={type.title}>Add your Google API key</Text>
            <Text style={[type.body, { marginTop: 10 }]}>
              Hi {username}, this is a one-time step. Your key is saved to your account on this device, so you won't be
              asked again. You can change it later in Settings.
            </Text>
          </View>

          <Field label="Google API key (Gemini)" secure value={key} onChangeText={(t) => { setKey(t); setError(''); }} placeholder="AIza... or AQ...." />
          {!!error && <Text style={{ color: colors.danger, marginBottom: 16, lineHeight: 20 }}>{error}</Text>}

          <Pressable onPress={() => Linking.openURL('https://aistudio.google.com/apikey')} hitSlop={8}>
            <Text style={{ color: colors.violetBright, fontSize: 15 }}>Don't have one? Create a free key at aistudio.google.com/apikey</Text>
          </Pressable>

          <View style={{ flex: 1 }} />
          <View style={{ paddingTop: 24 }}>
            <Button title="Verify and continue" onPress={submit} loading={loading} />
          </View>
          <Pressable onPress={() => signOut()} style={{ alignSelf: 'center', paddingTop: 18 }}>
            <Text style={{ color: colors.muted }}>Log out</Text>
          </Pressable>
        </ScrollView>
      </KeyboardAvoidingView>
    </Screen>
  );
}