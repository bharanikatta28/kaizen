import { useEffect, useMemo, useState } from 'react';
import { View, Text, ScrollView, StyleSheet, ActivityIndicator, Pressable, Alert } from 'react-native';
import * as Print from 'expo-print';
import * as Sharing from 'expo-sharing';
import Screen from '../components/Screen';
import Button from '../components/Button';
import Card from '../components/cards';
import GradientFill from '../components/GradientFill';
import { useAuth } from '../AuthContext';
import { useTheme } from '../Themecontext';
import { getReport, startSkillsInterview } from '../api';
import { saveReport } from '../db';
import { buildReportHtml } from '../Reporthtml';

let FS = null;
try {
  FS = require('expo-file-system/legacy');
} catch (e) {
  try { FS = require('expo-file-system'); } catch (e2) {}
}

export default function ReportScreen({ navigation, route }) {
  const { session, saved } = route.params; 
  const { token, username } = useAuth();
  const { colors, type } = useTheme();
  const s = useMemo(() => makeStyles(colors), [colors]);

  const [report, setReport] = useState(saved || null);
  const [error, setError] = useState(null);
  const [downloading, setDownloading] = useState(false);
  const [starting, setStarting] = useState(false);

  useEffect(() => {
    if (saved) return;
    getReport(token, session, username)
      .then(async (r) => {
        setReport(r);
        try { await saveReport(username, session.mode, r); } catch (e) {} 
      })
      .catch((e) => setError(e.message));
  }, []);

  const goHome = () => navigation.reset({ index: 0, routes: [{ name: 'Main' }] });

  const download = async () => {
    setDownloading(true);
    const html = buildReportHtml(report);
    try {
      const { uri } = await Print.printToFileAsync({ html, width: 612, height: 792 });

      
      let shareUri = uri;
      if (FS && FS.cacheDirectory && FS.copyAsync) {
        const dest = `${FS.cacheDirectory}AI-Interview-Report-${Date.now()}.pdf`;
        await FS.copyAsync({ from: uri, to: dest });
        shareUri = dest;
      }

      await Sharing.shareAsync(shareUri, {
        mimeType: 'application/pdf',
        UTI: 'com.adobe.pdf',
        dialogTitle: 'Save or share your report',
      });
    } catch (e) {
      
      try {
        await Print.printAsync({ html });
      } catch (e2) {
        Alert.alert('Could not create PDF', e2.message);
      }
    } finally {
      setDownloading(false);
    }
  };

  if (error) {
    return (
      <Screen style={{ justifyContent: 'center' }}>
        <Text style={{ color: colors.danger, textAlign: 'center', fontSize: 16, marginBottom: 20 }}>{error}</Text>
        <Button title="Back to home" onPress={goHome} />
      </Screen>
    );
  }
  if (!report) {
    return (
      <Screen style={{ justifyContent: 'center', alignItems: 'center' }}>
        <ActivityIndicator size="large" color={colors.violet} />
        <Text style={[type.body, { marginTop: 14 }]}>Generating your report…</Text>
      </Screen>
    );
  }

  const o = report.overall_performance;
  const d = report.answer_distribution;
  const info = report.candidate_information;
  
  const weakSkills = (report.skill_wise_performance || [])
    .filter((x) => x.skill && x.skill !== 'General' && x.percent < 85)
    .sort((a, b) => a.percent - b.percent)
    .slice(0, 3)
    .map((x) => x.skill);

  const practiceWeak = async () => {
    setStarting(true);
    try {
      const count = Math.min(10, Math.max(3, o.total_questions || 5));
      const next = await startSkillsInterview(token, weakSkills.join(', '), count);
      navigation.replace('Interview', { session: next, options: {} });
    } catch (e) {
      Alert.alert('Could not start practice', e.message);
    } finally {
      setStarting(false);
    }
  };

  const dist = [['Correct', 'correct', colors.success], ['Partial', 'partially_correct', colors.warn], ['Incorrect', 'incorrect', colors.danger], ['Unanswered', 'unanswered', colors.muted]];

  const Bar = ({ label, percent, right }) => (
    <View style={{ marginBottom: 12 }}>
      <View style={s.barHead}><Text style={s.barLabel}>{label}</Text><Text style={s.barLabel}>{right ?? `${percent}%`}</Text></View>
      <View style={s.track}><View style={[s.fill, { width: `${Math.max(0, Math.min(100, percent))}%` }]}><GradientFill stops={colors.gradient} /></View></View>
    </View>
  );
  const Section = ({ title, items, dot = colors.violetBright }) =>
    items && items.length ? (
      <Card style={{ marginTop: 14 }}>
        <Text style={s.h2}>{title}</Text>
        {items.map((t, i) => (<Text key={i} style={s.item}><Text style={{ color: dot }}>● </Text>{t}</Text>))}
      </Card>
    ) : null;

  return (
    <Screen>
      <ScrollView showsVerticalScrollIndicator={false} contentContainerStyle={{ paddingBottom: 24 }}>
        {saved && (
          <Pressable onPress={() => navigation.goBack()} hitSlop={12} style={{ paddingTop: 12 }}>
            <Text style={{ color: colors.violetBright, fontWeight: '600', fontSize: 16 }}>‹ Back</Text>
          </Pressable>
        )}
        <Text style={[type.title, { marginTop: 16 }]}>{report.report_title}</Text>
        <Text style={[type.body, { marginTop: 6 }]}>{report.tagline}</Text>

        <Card style={{ marginTop: 18 }}>
          {!!info.name && <Text style={s.name}>{info.name}</Text>}
          <Text style={type.body}>{report.interview_date} · {report.interview_time}{info.duration_minutes != null ? ` · ${info.duration_minutes} min` : ''}</Text>
          <Text style={[type.body, { marginTop: 4 }]}>{info.interview_type}</Text>
        </Card>

        <Card style={{ marginTop: 14, alignItems: 'center' }}>
          <View style={s.ring}><Text style={s.ringText}>{o.score_percent}%</Text></View>
          <Text style={s.rating}>{o.rating}</Text>
          <Text style={type.body}>{o.answered} of {o.total_questions} answered</Text>
        </Card>

        <View style={{ marginTop: 14 }}>
          <Button title={downloading ? 'Preparing PDF…' : 'Download report (PDF)'} onPress={download} loading={downloading} />
        </View>

        <Card style={{ marginTop: 14 }}>
          <Text style={s.h2}>Answer distribution</Text>
          {dist.map(([label, key, c]) => (
            <View key={key} style={s.distRow}>
              <View style={[s.dot, { backgroundColor: c }]} />
              <Text style={[s.item, { flex: 1 }]}>{label}</Text>
              <Text style={s.item}>{d[key].count} ({d[key].percent}%)</Text>
            </View>
          ))}
        </Card>

        <Card style={{ marginTop: 14 }}>
          <Text style={s.h2}>Skill-wise performance</Text>
          {report.skill_wise_performance.map((x) => <Bar key={x.skill} label={x.skill} percent={x.percent} />)}
        </Card>

        <Card style={{ marginTop: 14 }}>
          <Text style={s.h2}>Question-wise scores</Text>
          {report.question_wise_scores.map((x) => (
            <Bar key={x.question} label={x.question} percent={x.score == null ? 0 : (x.score / x.max_score) * 100} right={x.score == null ? '—' : `${x.score}/${x.max_score}`} />
          ))}
        </Card>

        <Card style={{ marginTop: 14 }}>
          <Text style={s.h2}>Overall feedback</Text>
          <Text style={s.item}>{report.overall_feedback.summary}</Text>
          <Text style={[s.item, { marginTop: 8 }]}>{report.overall_feedback.improvement_advice}</Text>
          <Text style={s.quote}>“{report.overall_feedback.motivational_quote}”</Text>
        </Card>

        <Section title="Strengths" items={report.strengths} dot={colors.success} />
        <Section title="Areas to improve" items={report.areas_to_improve} dot={colors.warn} />
        <Section title="Recommended topics" items={report.recommended_topics} />

        {weakSkills.length > 0 && (
          <Card style={{ marginTop: 14, borderColor: colors.violet }}>
            <Text style={s.h2}>Practice weak skills</Text>
            <Text style={s.item}>{weakSkills.join(', ')}</Text>
            <View style={{ marginTop: 12 }}>
              <Button title="Start practice round" onPress={practiceWeak} loading={starting} />
            </View>
          </Card>
        )}

        <Text style={[type.body, { textAlign: 'center', marginVertical: 22 }]}>{report.footer_message}</Text>
        <Button title={saved ? 'Back to history' : 'Start new interview'} variant="outline" onPress={saved ? () => navigation.goBack() : goHome} />
      </ScrollView>
    </Screen>
  );
}

const makeStyles = (colors) =>
  StyleSheet.create({
    name: { color: colors.text, fontSize: 20, fontWeight: '700', marginBottom: 4 },
    ring: { width: 130, height: 130, borderRadius: 65, borderWidth: 10, borderColor: colors.violet, borderRightColor: colors.orange, borderBottomColor: colors.orange, alignItems: 'center', justifyContent: 'center', marginVertical: 8 },
    ringText: { color: colors.text, fontSize: 32, fontWeight: '800' },
    rating: { color: colors.violetBright, fontSize: 18, fontWeight: '700', marginVertical: 6 },
    h2: { color: colors.orange, fontSize: 16, fontWeight: '700', marginBottom: 12 },
    item: { color: colors.text, lineHeight: 22, marginBottom: 4 },
    distRow: { flexDirection: 'row', alignItems: 'center', marginBottom: 6 },
    dot: { width: 10, height: 10, borderRadius: 5, marginRight: 10 },
    barHead: { flexDirection: 'row', justifyContent: 'space-between', marginBottom: 6 },
    barLabel: { color: colors.text, fontSize: 13 },
    track: { height: 8, backgroundColor: colors.bg, borderRadius: 4, overflow: 'hidden' },
    fill: { height: 8, backgroundColor: colors.violet, borderRadius: 4, overflow: 'hidden' },
    quote: { color: colors.violetBright, fontStyle: 'italic', marginTop: 12 },
  });