import { useKeepAwake } from 'expo-keep-awake';
import { router, useLocalSearchParams } from 'expo-router';
import { StatusBar } from 'expo-status-bar';
import { useEffect, useRef, useState } from 'react';
import { Pressable, ScrollView, Text, View } from 'react-native';
import { useSafeAreaInsets } from 'react-native-safe-area-context';
import { leaveIfLocked } from '../alarms';
import { ask, type Move } from '../assistant';
import { useConversation, type Turn } from '../conversation';
import { Glass, Scene } from '../Glass';
import { Icon } from '../Icon';
import { accent, controls, font, halo, onAccent } from '../look';
import { quiet, words } from '../parts';
import { Pulse } from '../Pulse';
import { clock, longDay } from '../time';

const colors = controls.dark;
const PHASES = { off: 'DayGoof', resting: 'DayGoof', listening: 'Listening', thinking: 'One moment', speaking: 'DayGoof' };

const PATIENCE = 12_000;  // a sleeping server must not keep me waiting after a Skip
const UNTOUCHED = 20_000;  // the buttons stay for a while. Then my last word counts
const SILENCE = 10_000;

/** Opens when the phone hears "Okay DayGoof", also over the lock screen. After a Skip, the secretary argues here. */
export default function WakeScreen() {
  const { top, bottom } = useSafeAreaInsets();
  const [said, setSaid] = useState('');
  const [reply, setReply] = useState('');
  const [moved, setMoved] = useState<Move[]>([]);
  const [canUndo, setCanUndo] = useState(false);
  const [choices, setChoices] = useState<string[]>([]);
  const { skip, title } = useLocalSearchParams<{ skip?: string; title?: string }>();
  const open = useRef(true);
  const offered = useRef(false);  // there are buttons to tap
  const answered = useRef(false);
  const timer = useRef<ReturnType<typeof setTimeout>>(undefined);
  useKeepAwake();

  const talk = useConversation({
    send: answer,
    patience: () => (offered.current ? UNTOUCHED : SILENCE),
    ended: (why, words) => {
      if (why === 'me') return;
      if (why !== 'problem') return close();
      setReply(words);  // no microphone, so the text stays until I close it
    },
  });

  useEffect(() => {
    talk.start(skip ? { askMe: false, opening: `Skip ${title}` } : {});
    return () => {
      open.current = false;
      clearTimeout(timer.current);
    };
  }, []);

  /** Sends one message and shows what comes back. The voice speaks it at the same time. */
  async function answer(text: string, turn: Turn) {
    const skipped = skip && !answered.current ? skip : undefined;
    answered.current = true;
    if (skipped) timer.current = setTimeout(close, PATIENCE);
    setSaid(text);
    setChoices([]);
    offered.current = false;
    setReply('');
    setMoved([]);
    setCanUndo(false);
    const reply = await ask(text, { aloud: true, skip: skipped, open: turn.open, onSpoken: spoken => {
      if (!turn.open()) return;
      if (skip && !spoken.choices.length && !spoken.text.endsWith('?')) return close();  // all is said, so back to my day
      turn.onSpoken();
    } });
    clearTimeout(timer.current);
    if (!open.current) return;
    if (skipped && !reply.ok) return close();
    setChoices(reply.choices);
    offered.current = reply.choices.length > 0;
    setReply(reply.text);
    setMoved(reply.plan.length ? reply.plan[0].blocks.map(b => ({ title: b.title, before: '', after: b.start })) : reply.moves.slice(0, 4));
    setCanUndo(reply.changed && !reply.choices.length && !/^undo/i.test(text));
  }

  function close() {
    if (!open.current) return;
    open.current = false;
    router.canGoBack() ? router.back() : router.replace('/');
    leaveIfLocked().catch(() => {});
  }

  const shade = halo('dark');
  const button = { flex: 1, minHeight: 48, borderRadius: 24, borderWidth: 1, borderColor: colors.line, backgroundColor: colors.row, alignItems: 'center', justifyContent: 'center' } as const;

  return (
    <Scene always="dark">
      <StatusBar style="light" />
      <View style={{ flex: 1, justifyContent: 'space-between', paddingHorizontal: 14, paddingTop: top + 28, paddingBottom: bottom + 14, backgroundColor: 'rgba(0,0,0,0.2)' }}>
        <View style={{ alignItems: 'center' }}>
          <Text maxFontSizeMultiplier={1} style={[{ fontFamily: font.bold, fontSize: 84, lineHeight: 98, letterSpacing: -2.5, color: '#ffffff' }, shade]}>{clock()}</Text>
          <Text style={[words(colors, 16), shade]}>{longDay()}</Text>
        </View>

        <Glass fixed always="dark" kind="bottomBar" radius={30} style={{ paddingVertical: 20, paddingHorizontal: 18, backgroundColor: colors.bar, maxHeight: '68%' }}>
          <View style={{ alignSelf: 'center', marginBottom: 12 }}>
            <Pulse on={talk.phase === 'listening' || talk.phase === 'thinking'}>
              <Pressable onPress={() => { talk.start(); }} disabled={talk.phase !== 'off'} accessibilityRole="button" accessibilityLabel="Speak"
                style={{ width: 72, height: 72, borderRadius: 36, backgroundColor: accent, alignItems: 'center', justifyContent: 'center' }}>
                <Icon name="mic" size={28} color={onAccent} />
              </Pressable>
            </Pulse>
          </View>
          <Text accessibilityLiveRegion="polite" style={[quiet(colors), { textAlign: 'center' }]}>{PHASES[talk.phase]}</Text>
          <Text style={[words(colors, 20), { fontFamily: font.strong, textAlign: 'center', marginTop: 4 }]}>{talk.words || said}</Text>
          <ScrollView style={{ flexGrow: 0 }}>
            {!!reply && <Text style={[words(colors, 16), { marginTop: 8 }]}>{reply}</Text>}
            {moved.map(m => (
              <View key={`${m.title}${m.after}`} style={{ flexDirection: 'row', justifyContent: 'space-between', gap: 10, marginTop: 6, paddingVertical: 9, paddingHorizontal: 12, borderRadius: 12, borderWidth: 1, borderColor: colors.line, backgroundColor: colors.row }}>
                <Text style={[words(colors, 14), { flex: 1 }]}>{m.title}</Text>
                <Text style={words(colors, 14)}>
                  {!!m.before && <Text style={{ color: colors.soft, textDecorationLine: 'line-through' }}>{m.before}</Text>}
                  <Text style={{ fontFamily: font.strong }}>  {m.after}</Text>
                </Text>
              </View>
            ))}
          </ScrollView>
          {choices.length > 0 && (
            <View style={{ gap: 8, marginTop: 14 }}>
              {choices.map((choice, i) => (
                <Pressable key={choice} onPress={() => talk.say(choice)} accessibilityRole="button"
                  style={[button, { flex: 0 }, i === 0 && { backgroundColor: accent, borderColor: accent }]}>
                  <Text style={[words(colors), { fontFamily: font.strong }, i === 0 && { color: onAccent }]}>{choice}</Text>
                </Pressable>
              ))}
            </View>
          )}
          <View style={{ flexDirection: 'row', gap: 10, marginTop: 14 }}>
            {canUndo && <Pressable onPress={() => talk.say('Undo')} accessibilityRole="button" style={button}><Text style={[words(colors), { fontFamily: font.strong }]}>Undo</Text></Pressable>}
            <Pressable onPress={close} accessibilityRole="button" style={button}><Text style={[words(colors), { fontFamily: font.strong }]}>Close</Text></Pressable>
          </View>
        </Glass>
      </View>
    </Scene>
  );
}
