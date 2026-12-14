import { useEffect, useMemo, useRef, useState } from 'react';
import {
  View, Text, Pressable, Alert, ScrollView, StyleSheet, KeyboardAvoidingView, Platform, Switch,
} from 'react-native';
import * as DocumentPicker from 'expo-document-picker';
import Screen from '../components/Screen';
import Field from '../components/Field';
import Button from '../components/Button';
import Card from '../components/cards';
import { useAuth } from '../AuthContext';
import { useTheme } from '../Themecontext';
import { startResumeInterview, startSkillsInterview } from '../api';
import { ROLES, COMPANIES, buildSkills } from '../presets';
import { checkSkills } from '../validateSkills';

const TIMERS = [[0, 'Off'], [60, '1 min'], [120, '2 min'], [180, '3 min']];

export default function HomeScreen({ navigation }) {
  const { username, token } = useAuth();
  const { colors, radius, type } = useTheme();
  const s = useMemo(() => makeStyles(colors, radius), [colors, radius]);

  const [mode, setMode] = useState('resume'); // 'resume' | 'skills' | 'role'
  const [file, setFile] = useState(null);
  const [skills, setSkills] = useState('');
  const [role, setRole] = useState(null);
  const [company, setCompany] = useState(null);
  const [roleSkills, setRoleSkills] = useState('');
  const [count, setCount] = useState(5);
  const [loading, setLoading] = useState(false);

  // interview options
  const [timerSec, setTimerSec] = useState(0);
  const [voice, setVoice] = useState(false);
  const [mock, setMock] = useState(false);

  // hold + or - to keep changing the number of questions
  const delayRef = useRef(null);
  const repeatRef = useRef(null);
  const stopHold = () => {
    clearTimeout(delayRef.current);
    clearInterval(repeatRef.current);
  };
  const step = (dir) => setCount((c) => Math.min(20, Math.max(1, c + dir)));
  const startHold = (dir) => {
    stopHold();
    step(dir);
    delayRef.current = setTimeout(() => {
      repeatRef.current = setInterval(() => step(dir), 90);
    }, 350);
  };
  useEffect(() => stopHold, []);

  const pickRole = (r) => {
    const next = role === r ? null : r;
    setRole(next);
    setRoleSkills(buildSkills(next, company));
  };
  const pickCompany = (c) => {
    const next = company === c ? null : c;
    setCompany(next);
    setRoleSkills(buildSkills(role, next));
  };

  const pickPdf = async () => {
    const res = await DocumentPicker.getDocumentAsync({ type: 'application/pdf', copyToCacheDirectory: true });
    if (!res.canceled) setFile(res.assets[0]);
  };

  const start = async () => {
    const skillText = mode === 'role' ? roleSkills.trim() : skills.trim();
    if (mode === 'resume' && !file) return Alert.alert('Resume needed', 'Please choose your resume PDF.');
    if (mode === 'skills' && !skillText) return Alert.alert('Skills needed', 'Enter at least one skill.');
    if (mode === 'role' && !skillText) return Alert.alert('Pick a role', 'Choose a role (and optionally a company).');
    if (mode !== 'resume') {
      const problem = checkSkills(skillText);
      if (problem) return Alert.alert('Check your skills', problem);
    }

    setLoading(true);
    try {
      const session =
        mode === 'resume'
          ? await startResumeInterview(token, file, count)
          : await startSkillsInterview(token, skillText, count);
      navigation.navigate('Interview', { session, options: { voice, timerSec, mock } });
    } catch (err) {
      Alert.alert('Could not start', err.message);
    } finally {
      setLoading(false);
    }
  };

  const Option = ({ id, icon, title, sub }) => (
    <Pressable onPress={() => setMode(id)} style={[s.option, mode === id && s.optionActive]}>
      <Text style={{ fontSize: 24 }}>{icon}</Text>
      <Text style={s.optTitle}>{title}</Text>
      <Text style={s.optSub}>{sub}</Text>
    </Pressable>
  );

  const Chip = ({ label, active, onPress, tone }) => (
    <Pressable onPress={onPress} style={[s.chip, active && (tone === 'orange' ? s.chipActiveOrange : s.chipActive)]}>
      <Text style={[s.chipText, active && { color: colors.onPrimary }]}>{label}</Text>
    </Pressable>
  );

  return (
    <Screen edges={['left', 'right']}>
      <KeyboardAvoidingView style={{ flex: 1 }} behavior={Platform.OS === 'ios' ? 'padding' : undefined}>
        <ScrollView keyboardShouldPersistTaps="handled" showsVerticalScrollIndicator={false}>
          <Text style={[type.label, { paddingTop: 16 }]}>Hi, {username}</Text>

          <Text style={[type.title, { marginTop: 8 }]}>Start your interview</Text>
          <Text style={[type.body, { marginTop: 8, marginBottom: 20 }]}>Choose how your questions should be created.</Text>

          <View style={{ flexDirection: 'row', gap: 10 }}>
            <Option id="resume" icon="📄" title="Resume" sub="From your PDF" />
            <Option id="skills" icon="⚡" title="Skills" sub="Type skills" />
            <Option id="role" icon="🏢" title="Role" sub="Role / company" />
          </View>

          <Card style={{ marginTop: 18 }}>
            {mode === 'resume' && (
              <>
                <Text style={[type.label, { marginBottom: 8 }]}>Resume (PDF, max 10 MB)</Text>
                <Pressable onPress={pickPdf} style={s.drop}>
                  <Text style={{ fontSize: 28 }}>{file ? '✅' : '⬆️'}</Text>
                  <Text style={{ color: colors.text, maxWidth: '90%' }} numberOfLines={1}>{file ? file.name : 'Tap to choose a PDF'}</Text>
                </Pressable>
              </>
            )}

            {mode === 'skills' && (
              <Field label="Skills (comma separated)" value={skills} onChangeText={setSkills} placeholder="Python, SQL, React" autoCapitalize="sentences" style={{ marginBottom: 0 }} />
            )}

            {mode === 'role' && (
              <>
                <Text style={[type.label, { marginBottom: 10 }]}>Role</Text>
                <View style={s.chips}>
                  {Object.keys(ROLES).map((r) => <Chip key={r} label={r} active={role === r} onPress={() => pickRole(r)} />)}
                </View>
                <Text style={[type.label, { marginTop: 16, marginBottom: 10 }]}>Company style (optional)</Text>
                <View style={s.chips}>
                  {Object.keys(COMPANIES).map((c) => <Chip key={c} label={c} tone="orange" active={company === c} onPress={() => pickCompany(c)} />)}
                </View>
                <Field label="Topics (you can edit)" value={roleSkills} onChangeText={setRoleSkills} placeholder="Pick a role above" autoCapitalize="sentences" style={{ marginTop: 18, marginBottom: 0 }} />
              </>
            )}

            <Text style={[type.label, { marginTop: 20, marginBottom: 12 }]}>Number of questions (hold + / − to change fast)</Text>
            <View style={s.stepper}>
              <Pressable style={[s.stepBtn, { backgroundColor: colors.orange }]} onPressIn={() => startHold(-1)} onPressOut={stopHold}><Text style={s.stepTxt}>−</Text></Pressable>
              <Text style={s.count}>{count}</Text>
              <Pressable style={s.stepBtn} onPressIn={() => startHold(1)} onPressOut={stopHold}><Text style={s.stepTxt}>+</Text></Pressable>
            </View>
          </Card>

          <Card style={{ marginTop: 14 }}>
            <Text style={[type.label, { marginBottom: 10 }]}>Time per question</Text>
            <View style={s.chips}>
              {TIMERS.map(([sec, label]) => <Chip key={sec} label={label} tone="orange" active={timerSec === sec} onPress={() => setTimerSec(sec)} />)}
            </View>

            <View style={s.switchRow}>
              <View style={{ flex: 1, paddingRight: 12 }}>
                <Text style={s.switchTitle}>🔊 Voice interviewer</Text>
                <Text style={s.switchSub}>Reads each question aloud and listens for your answer</Text>
              </View>
              <Switch value={voice} onValueChange={setVoice} trackColor={{ true: colors.violet, false: colors.border }} thumbColor="#fff" />
            </View>

            <View style={s.switchRow}>
              <View style={{ flex: 1, paddingRight: 12 }}>
                <Text style={s.switchTitle}>🎯 Mock interview mode</Text>
                <Text style={s.switchSub}>No feedback until the end. Uses 2 min per question if the timer is off</Text>
              </View>
              <Switch value={mock} onValueChange={setMock} trackColor={{ true: colors.orange, false: colors.border }} thumbColor="#fff" />
            </View>
          </Card>

          <View style={{ marginTop: 22 }}>
            <Button title="Generate questions" onPress={start} loading={loading} />
          </View>
          {loading && <Text style={[type.body, { textAlign: 'center', marginTop: 12 }]}>Preparing your questions, this can take a few seconds…</Text>}

          <View style={{ height: 24 }} />
        </ScrollView>
      </KeyboardAvoidingView>
    </Screen>
  );
}

const makeStyles = (colors, radius) =>
  StyleSheet.create({
    top: { flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center', paddingTop: 12 },
    gear: { width: 42, height: 42, borderRadius: 21, backgroundColor: colors.surface, borderWidth: 1, borderColor: colors.border, alignItems: 'center', justifyContent: 'center' },
    option: { flex: 1, backgroundColor: colors.surface, borderRadius: radius.lg, padding: 12, borderWidth: 1.5, borderColor: colors.border },
    optionActive: { borderColor: colors.violet, borderRightColor: colors.orange, borderBottomColor: colors.orange, backgroundColor: colors.surfaceAlt },
    optTitle: { color: colors.text, fontWeight: '700', fontSize: 15, marginTop: 6 },
    optSub: { color: colors.muted, fontSize: 11, marginTop: 2 },
    drop: { borderWidth: 1.5, borderStyle: 'dashed', borderColor: colors.violet, borderRadius: radius.md, paddingVertical: 24, alignItems: 'center', gap: 6 },
    chips: { flexDirection: 'row', flexWrap: 'wrap', gap: 8 },
    chip: { paddingHorizontal: 14, paddingVertical: 8, borderRadius: 20, borderWidth: 1.5, borderColor: colors.border, backgroundColor: colors.bg },
    chipActive: { backgroundColor: colors.violet, borderColor: colors.violet },
    chipActiveOrange: { backgroundColor: colors.orange, borderColor: colors.orange },
    chipText: { color: colors.text, fontSize: 13, fontWeight: '600' },
    stepper: { flexDirection: 'row', alignItems: 'center', justifyContent: 'center', gap: 28 },
    stepBtn: { width: 46, height: 46, borderRadius: 23, backgroundColor: colors.violet, alignItems: 'center', justifyContent: 'center' },
    stepTxt: { color: colors.onPrimary, fontSize: 24, fontWeight: '700' },
    count: { color: colors.text, fontSize: 28, fontWeight: '800', minWidth: 40, textAlign: 'center' },
    switchRow: { flexDirection: 'row', alignItems: 'center', marginTop: 18 },
    switchTitle: { color: colors.text, fontWeight: '700', fontSize: 15 },
    switchSub: { color: colors.muted, fontSize: 12, marginTop: 3, lineHeight: 17 },
  });