import { useCallback, useState } from 'react';
import { View, Text, Pressable, ScrollView, Alert } from 'react-native';
import { useFocusEffect } from '@react-navigation/native';
import Screen from '../components/Screen';
import HistoryItem from '../components/Historyitem';
import { useAuth } from '../AuthContext';
import { useTheme } from '../Themecontext';
import { listReports, loadReport, deleteReport, clearUserReports } from '../db';

export default function HistoryScreen({ navigation }) {
  const { username } = useAuth();
  const { colors, type } = useTheme();
  const [items, setItems] = useState([]);

  const reload = useCallback(() => listReports(username).then(setItems).catch(() => setItems([])), [username]);
  useFocusEffect(useCallback(() => { reload(); }, [reload]));

  const open = async (item) => {
    const saved = await loadReport(item.id);
    if (saved) navigation.navigate('Report', { saved });
  };

  const remove = (item) =>
    Alert.alert('Delete this report?', 'It will be removed from your history.', [
      { text: 'Cancel', style: 'cancel' },
      { text: 'Delete', style: 'destructive', onPress: async () => { await deleteReport(item.id); reload(); } },
    ]);

  const clearAll = () =>
    Alert.alert('Clear all history?', 'All your saved reports will be deleted. This cannot be undone.', [
      { text: 'Cancel', style: 'cancel' },
      { text: 'Clear all', style: 'destructive', onPress: async () => { await clearUserReports(username); reload(); } },
    ]);

  return (
    <Screen edges={['left', 'right']}>
      <View style={{ flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center', paddingTop: 16 }}>
        <Text style={type.title}>Your reports</Text>
        {items.length > 0 && (
          <Pressable onPress={clearAll} hitSlop={12}>
            <Text style={{ color: colors.danger, fontWeight: '600', fontSize: 15 }}>Clear all</Text>
          </Pressable>
        )}
      </View>
      <Text style={[type.body, { marginTop: 6, marginBottom: 18 }]}>Tap a report to open it. Tap 🗑️ to delete it.</Text>

      <ScrollView showsVerticalScrollIndicator={false}>
        {items.length === 0 ? (
          <Text style={type.body}>No reports yet. Finish an interview and your report will be saved here.</Text>
        ) : (
          items.map((h) => <HistoryItem key={h.id} item={h} onPress={() => open(h)} onDelete={() => remove(h)} />)
        )}
        <View style={{ height: 24 }} />
      </ScrollView>
    </Screen>
  );
}