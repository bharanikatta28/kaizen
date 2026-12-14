import { useEffect, useMemo, useRef, useState } from 'react';
import { View, Text, TextInput, Pressable, ScrollView, StyleSheet, Alert, KeyboardAvoidingView, Platform } from 'react-native';
import Screen from '../components/Screen';
import Button from '../components/Button';
import Card from '../components/cards';
import GradientFill from '../components/GradientFill';
import { useAuth } from '../AuthContext';
import { useTheme } from '../Themecontext';
import { submitAnswer } from '../api';
import { scoreColor } from '../scorecolor';


let Speech = { speak() {}, stop() {} };
let speechAvailable = false;
try {
  Speech = require('expo-speech');
  speechAvailable = true;
} catch (e) {}


let SR = null;
try {
  SR = require('expo-speech-recognition');
} catch (e) {}
const useSpeechEvent = SR ? SR.useSpeechRecognitionEvent : () => {};

const fmt = (sec) => `${Math.floor(sec / 60)}:${String(sec % 60).padStart(2, '0')}`;

export default function InterviewScreen({ navigation, route }) {
  const { session, options = {} } = route.params;
  const { voice = false, timerSec = 0, mock = false } = options;
  const limit = timerSec || (mock ? 120 : 0); // mock mode always has a timer

  const { token } = useAuth();
  const { colors, radius, type } = useTheme();
  const s = useMemo(() => makeStyles(colors, radius), [colors, radius]);
  const total = session.questions.length;

  const [index, setIndex] = useState(0);
  const [text, setText] = useState('');
  const [results, setResults] = useState({});
  const [busy, setBusy] = useState(false);
  const [listening, setListening] = useState(false);
  const [speaking, setSpeaking] = useState(false);
  const [timeLeft, setTimeLeft] = useState(limit);

  
  const baseRef = useRef('');
  const finalRef = useRef('');
  const interimRef = useRef('');
  const latest = useRef({}); 

  const q = session.questions[index];
  const result = results[q.id];
  const isLast = index === total - 1;
  const showResult = !mock && !!result;

  const currentText = () => [baseRef.current, finalRef.current, interimRef.current].filter(Boolean).join(' ');
  const render = () => setText(currentText());

  
  useSpeechEvent('result', (e) => {
    const t = (e.results && e.results[0] && e.results[0].transcript) || '';
    if (e.isFinal) {
      finalRef.current = [finalRef.current, t].filter(Boolean).join(' ');
      interimRef.current = '';
    } else {
      interimRef.current = t;
    }
    render();
  });
  useSpeechEvent('end', () => {
    setListening(false);
    latest.current.onSpeechEnd();
  });
  useSpeechEvent('error', (e) => {
    setListening(false);
    if (e.error !== 'no-speech' && e.error !== 'aborted') Alert.alert('Mic error', e.message || e.error);
  });

  const startListening = async () => {
    if (!SR) return false;
    const mod = SR.ExpoSpeechRecognitionModule;
    const perm = await mod.requestPermissionsAsync();
    if (!perm.granted) {
      Alert.alert('Permission needed', 'Please allow microphone and speech recognition.');
      return false;
    }
    baseRef.current = latest.current.text.trim();
    finalRef.current = '';
    interimRef.current = '';
    mod.start({ lang: 'en-US', interimResults: true, continuous: true });
    setListening(true);
    return true;
  };
  const stopListening = () => {
    try { SR && SR.ExpoSpeechRecognitionModule.stop(); } catch (e) {}
  };

  const toggleMic = async () => {
    if (!SR) {
      return Alert.alert('Live captions unavailable', 'Live captions need a development build. They do not work in Expo Go.');
    }
    Speech.stop();
    if (listening) return stopListening();
    startListening();
  };

  const onSpeakPress = () => {
    if (!speechAvailable) {
      return Alert.alert('Voice not available', 'Rebuild the app once with: npx expo run:android (expo-speech is not in the installed app yet).');
    }
    if (speaking) {
      Speech.stop();
      return setSpeaking(false);
    }
    stopListening();
    speakQuestion();
  };

  const speakQuestion = () => {
    Speech.stop();
    const opts = {
      rate: 0.95,
      onStart: () => setSpeaking(true),
      onStopped: () => setSpeaking(false),
      onDone: () => {
        setSpeaking(false);
        
        if (voice && SR && !latest.current.results[q.id]) latest.current.startListening();
      },
    };
    Speech.speak(q.text, {
      ...opts,
      language: 'en-US',
      
      onError: () => {
        try {
          Speech.speak(q.text, { ...opts, onError: () => setSpeaking(false) });
        } catch (e) {
          setSpeaking(false);
        }
      },
    });
  };


  const finish = (res = results) => {
    if (!Object.keys(res).length) return Alert.alert('No answers yet', 'Answer at least one question to get a report.');
    navigation.replace('Report', { session });
  };

  const goNext = (res = results) => {
    Speech.stop();
    stopListening();
    if (isLast) return finish(res);
    setIndex(index + 1);
  };

  const submit = async (override) => {
    const answer = (typeof override === 'string' ? override : text).trim();
    if (!answer) return Alert.alert('Empty answer', 'Type your answer or use the mic.');
    Speech.stop();
    stopListening();
    setBusy(true);
    try {
      const r = await submitAnswer(token, session, q, { text: answer });
      const merged = { ...results, [q.id]: r };
      setResults(merged);
      if (mock) {
        goNext(merged); 
      } else if (voice) {
        Speech.speak(`You scored ${r.score} out of 10.`, { language: 'en-US' });
      }
    } catch (err) {
      Alert.alert('Could not submit', err.message);
    } finally {
      setBusy(false);
    }
  };

  const onTimeUp = () => {
    stopListening();
    const t = (currentText() || text).trim();
    if (t) submit(t);
    else goNext();
  };

  
  const onSpeechEnd = () => {
    if (!voice || latest.current.results[q.id] || busy) return;
    const t = (currentText() || latest.current.text).trim();
    if (t.split(/\s+/).filter(Boolean).length >= 4) submit(t);
  };

  latest.current = { text, results, startListening, onSpeechEnd };

  
  useEffect(() => {
    setText('');
    baseRef.current = '';
    finalRef.current = '';
    interimRef.current = '';
    Speech.stop();
    if (voice) speakQuestion();
  }, [index]);

  
  useEffect(() => {
    if (!limit) return;
    setTimeLeft(limit);
    const id = setInterval(() => setTimeLeft((t) => (t > 0 ? t - 1 : 0)), 1000);
    return () => clearInterval(id);
  }, [index]);

  useEffect(() => {
    if (limit && timeLeft === 0 && !results[q.id] && !busy) onTimeUp();
  }, [timeLeft]);

  useEffect(
    () => () => {
      Speech.stop();
      try { SR && SR.ExpoSpeechRecognitionModule.abort(); } catch (e) {}
    },
    []
  );

  return (
    <Screen>
      <KeyboardAvoidingView style={{ flex: 1 }} behavior={Platform.OS === 'ios' ? 'padding' : undefined}>
        <ScrollView keyboardShouldPersistTaps="handled" showsVerticalScrollIndicator={false}>
          <View style={s.headRow}>
            <Text style={[type.label, { marginTop: 4 }]}>
              {mock ? '🎯 Mock · ' : ''}Question {index + 1} of {total}
            </Text>
            {!!limit && (
              <View style={[s.timer, timeLeft <= 15 && { borderColor: colors.danger }]}>
                <Text style={[s.timerText, timeLeft <= 15 && { color: colors.danger }]}>⏱ {fmt(timeLeft)}</Text>
              </View>
            )}
          </View>
          <View style={s.track}><View style={[s.fill, { width: `${((index + 1) / total) * 100}%` }]}><GradientFill stops={colors.gradient} /></View></View>

          <Card style={{ marginTop: 20 }}>
            <View style={s.cardTop}>
              <View style={s.tag}><Text style={s.tagText}>{q.tag}</Text></View>
              <Pressable onPress={onSpeakPress} hitSlop={8} style={[s.speakBtn, speaking && { backgroundColor: colors.violet }]}>
                <Text style={[s.speakText, speaking && { color: colors.onPrimary }]}>{speaking ? '⏹ Stop' : '🔊 Read question'}</Text>
              </Pressable>
            </View>
            <Text style={s.question}>{q.text}</Text>
          </Card>

          {!showResult ? (
            <>
              <View style={s.answerHead}>
                <Text style={type.label}>Your answer</Text>
                {listening && <Text style={{ color: colors.danger, fontWeight: '700' }}>● Live captions</Text>}
              </View>
              <TextInput
                style={[s.input, listening && { borderColor: colors.violet }]}
                placeholder="Type your answer, or tap the mic and start speaking…"
                placeholderTextColor={colors.muted}
                selectionColor={colors.violetBright}
                value={text}
                onChangeText={setText}
                multiline
                editable={!busy && !listening}
              />

              <View style={s.actions}>
                <Pressable onPress={toggleMic} disabled={busy} style={[s.mic, listening && { backgroundColor: colors.danger, borderColor: colors.danger }]}>
                  <Text style={{ fontSize: 26 }}>{listening ? '⏹' : '🎤'}</Text>
                </Pressable>
                <View style={{ flex: 1 }}>
                  <Button title="Submit answer" onPress={() => submit()} loading={busy} disabled={listening} />
                </View>
              </View>
              <Text style={[type.body, s.hint]}>
                {listening
                  ? 'Listening… tap ⏹ when you finish'
                  : busy
                  ? mock ? 'Saving your answer…' : 'Evaluating your answer…'
                  : mock
                  ? 'Mock mode: your score appears in the final report'
                  : 'You can edit the captions before submitting'}
              </Text>
            </>
          ) : (
            <Card style={{ marginTop: 20, borderColor: scoreColor(result.score, colors) }}>
              <Text style={type.label}>Your answer</Text>
              <Text style={{ color: colors.text, lineHeight: 22, marginTop: 6 }}>{result.transcript || text}</Text>
              <View style={{ flexDirection: 'row', alignItems: 'baseline', gap: 8, marginTop: 14 }}>
                <Text style={{ fontSize: 32, fontWeight: '800', color: scoreColor(result.score, colors) }}>{result.score}/10</Text>
                <Text style={{ color: colors.muted }}>Score</Text>
              </View>
              <Text style={{ color: colors.text, marginTop: 8, lineHeight: 22 }}>{result.feedback}</Text>
            </Card>
          )}

          <View style={{ marginTop: 22, gap: 10, paddingBottom: 12 }}>
            {showResult ? (
              <Button title={isLast ? 'Finish and view report' : 'Next question'} onPress={() => goNext()} />
            ) : (
              <Button title={isLast ? 'Skip and finish' : 'Skip'} variant="outline" onPress={() => goNext()} disabled={busy || listening} />
            )}
            {!isLast && Object.keys(results).length > 0 && (
              <Button title="End interview and view report" variant="outline" onPress={() => finish()} />
            )}
          </View>
        </ScrollView>
      </KeyboardAvoidingView>
    </Screen>
  );
}

const makeStyles = (colors, radius) =>
  StyleSheet.create({
    headRow: { flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center', marginTop: 8 },
    timer: { borderWidth: 1.5, borderColor: colors.orange, borderRadius: 14, paddingHorizontal: 10, paddingVertical: 4 },
    timerText: { color: colors.text, fontWeight: '700', fontVariant: ['tabular-nums'] },
    track: { height: 8, backgroundColor: colors.surface, borderRadius: 4, marginTop: 8, overflow: 'hidden' },
    fill: { height: 8, backgroundColor: colors.violet, borderRadius: 4, overflow: 'hidden' },
    cardTop: { flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center', marginBottom: 10 },
    speakBtn: { borderWidth: 1.5, borderColor: colors.violet, borderRadius: 16, paddingHorizontal: 12, paddingVertical: 6 },
    speakText: { color: colors.violetBright, fontWeight: '700', fontSize: 13 },
    tag: { backgroundColor: colors.violetDeep, paddingHorizontal: 10, paddingVertical: 4, borderRadius: 10 },
    tagText: { color: '#fff', fontSize: 12, fontWeight: '600' },
    question: { color: colors.text, fontSize: 20, fontWeight: '700', lineHeight: 28 },
    answerHead: { flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center', marginTop: 20, marginBottom: 8 },
    input: { backgroundColor: colors.surface, color: colors.text, borderRadius: radius.md, borderWidth: 1.5, borderColor: colors.border, padding: 14, minHeight: 150, textAlignVertical: 'top', fontSize: 16 },
    actions: { flexDirection: 'row', gap: 12, marginTop: 14, alignItems: 'center' },
    mic: { width: 56, height: 56, borderRadius: 28, backgroundColor: colors.surfaceAlt, borderWidth: 1.5, borderColor: colors.violet, alignItems: 'center', justifyContent: 'center' },
    hint: { textAlign: 'center', marginTop: 10, fontSize: 13 },
  });