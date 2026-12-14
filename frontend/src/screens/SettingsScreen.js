import { useMemo, useState } from 'react';
import { View, Text, Pressable, ScrollView, Alert, StyleSheet, KeyboardAvoidingView, Platform } from 'react-native';
import Screen from '../components/Screen';
import Field from '../components/Field';
import Button from '../components/Button';
import Card from '../components/cards';
import { useAuth } from '../AuthContext';
import { useTheme } from '../Themecontext';
import { deleteAccount, validateGoogleKey } from '../api';
import { clearUserReports } from '../db';

export default function SettingsScreen({ navigation }) {
  const { username, token, apiKey, saveApiKey, removeApiKey, signOut } = useAuth();
  const { colors, radius, type, mode, setMode } = useTheme();
  const s = useMemo(() => makeStyles(colors, radius), [colors, radius]);

  const [showKey, setShowKey] = useState(false);
  const [newKey, setNewKey] = useState('');
  const [keyError, setKeyError] = useState('');
  const [savingKey, setSavingKey] = useState(false);

  const [password, setPassword] = useState('');
  const [deleting, setDeleting] = useState(false);

  const shown = !apiKey ? 'Not set' : showKey ? apiKey : `${apiKey.slice(0, 4)}${'•'.repeat(12)}${apiKey.slice(-4)}`;

  const changeKey = async () => {
    const k = newKey.trim();
    // No prefix rule: Google issues both "AIza..." and "AQ...." keys.
    // validateGoogleKey below is the real check.
    if (k.length < 20 || /\s/.test(k)) {
      return setKeyError('That does not look like a valid Google API key. Check what you pasted.');
    }
    setKeyError('');
    setSavingKey(true);
    try {
      const r = await validateGoogleKey(k);
      if (!r.ok) return setKeyError(r.message);
      await saveApiKey(k);
      setNewKey('');
      Alert.alert('API key updated', 'Your new key is saved to this account.');
    } catch (err) {
      setKeyError(err.message || 'Could not save the key. Try again.');
    } finally {
      setSavingKey(false);
    }
  };

  const confirmRemoveKey = () =>
    Alert.alert('Delete saved API key?', 'The key will be removed from this account. You will be asked to add a new one.', [
      { text: 'Cancel', style: 'cancel' },
      { text: 'Delete key', style: 'destructive', onPress: () => removeApiKey() },
    ]);

  const doDelete = async () => {
    setDeleting(true);
    try {
      await deleteAccount(token, username, password);
      await clearUserReports(username);
      await signOut({ forget: true }); // also removes the saved API key
    } catch (err) {
      setDeleting(false);
      Alert.alert('Could not delete account', err.message);
    }
  };

  const confirmDelete = () => {
    if (!password) return Alert.alert('Enter your password', 'Type your password to confirm deletion.');
    Alert.alert('Delete account?', 'This permanently deletes your account, saved API key and report history. This cannot be undone.', [
      { text: 'Cancel', style: 'cancel' },
      { text: 'Delete', style: 'destructive', onPress: doDelete },
    ]);
  };

  return (
    <Screen edges={['left', 'right']}>
      <KeyboardAvoidingView style={{ flex: 1 }} behavior={Platform.OS === 'ios' ? 'padding' : undefined}>
        <ScrollView keyboardShouldPersistTaps="handled" showsVerticalScrollIndicator={false}>
          <Text style={[type.title, { marginTop: 16 }]}>Settings</Text>
          <Text style={[type.body, { marginTop: 6 }]}>Signed in as {username}</Text>

          <Text style={s.section}>Appearance</Text>
          <View style={s.tabs}>
            {[['dark', '🌙  Dark'], ['light', '☀️  Light']].map(([value, label]) => (
              <Pressable key={value} onPress={() => setMode(value)} style={[s.tab, mode === value && s.tabActive]}>
                <Text style={[s.tabText, mode === value && { color: colors.onPrimary }]}>{label}</Text>
              </Pressable>
            ))}
          </View>

          <Text style={s.section}>Google API key</Text>
          <Card>
            <Text style={type.label}>Saved key</Text>
            <View style={s.keyRow}>
              <Text style={s.keyText} numberOfLines={1}>{shown}</Text>
              {!!apiKey && (
                <Pressable onPress={() => setShowKey((v) => !v)} hitSlop={10}>
                  <Text style={{ color: colors.violetBright, fontWeight: '600' }}>{showKey ? 'Hide' : 'Show'}</Text>
                </Pressable>
              )}
            </View>
            <Field label="Change API key" secure value={newKey} onChangeText={(t) => { setNewKey(t); setKeyError(''); }} placeholder="Paste your Google API key" style={{ marginTop: 18, marginBottom: 8 }} />
            {!!keyError && <Text style={{ color: colors.danger, marginBottom: 10, lineHeight: 20 }}>{keyError}</Text>}
            <Button title="Verify and save new key" onPress={changeKey} loading={savingKey} disabled={!newKey.trim()} />
            {!!apiKey && (
              <View style={{ marginTop: 12 }}>
                <Button title="Delete saved key" variant="danger" onPress={confirmRemoveKey} />
              </View>
            )}
          </Card>

          <Text style={s.section}>Account</Text>
          <Button title="Log out" variant="outline" onPress={() => signOut()} disabled={deleting} />
          <View style={{ height: 22 }} />
          <Field label="Password (to delete account)" secure value={password} onChangeText={setPassword} placeholder="Your password" />
          <Button title="Delete account" variant="danger" onPress={confirmDelete} loading={deleting} />
          <View style={{ height: 32 }} />
        </ScrollView>
      </KeyboardAvoidingView>
    </Screen>
  );
}

const makeStyles = (colors, radius) =>
  StyleSheet.create({
    section: { color: colors.text, fontSize: 18, fontWeight: '700', marginTop: 28, marginBottom: 12 },
    tabs: { flexDirection: 'row', backgroundColor: colors.surface, borderRadius: radius.md, padding: 4, borderWidth: 1, borderColor: colors.border },
    tab: { flex: 1, height: 46, alignItems: 'center', justifyContent: 'center', borderRadius: radius.sm },
    tabActive: { backgroundColor: colors.violet },
    tabText: { color: colors.muted, fontWeight: '700', fontSize: 15 },
    keyRow: { flexDirection: 'row', alignItems: 'center', justifyContent: 'space-between', marginTop: 8, gap: 12 },
    keyText: { flex: 1, color: colors.text, fontSize: 15, fontFamily: Platform.OS === 'ios' ? 'Menlo' : 'monospace' },
  });