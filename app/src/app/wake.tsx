import { useKeepAwake } from 'expo-keep-awake';
import { router, useLocalSearchParams } from 'expo-router';
import { StatusBar } from 'expo-status-bar';
import { useEffect, useRef, useState } from 'react';
import { Pressable, ScrollView, Text, View } from 'react-native';
import { useSafeAreaInsets } from 'react-native-safe-area-context';
import { leaveIfLocked } from '../alarms';
import { ask, type Move } from '../assistant';
import { useEars } from '../ears';
import { Glass, Scene } from '../Glass';
import { Icon } from '../Icon';
import { accent, controls, font, halo, onAccent } from '../look';
import { quiet, words } from '../parts';
import { Pulse } from '../Pulse';
import { clock, longDay } from '../time';
import { hush } from '../voice';
import { listenAgain, pauseWake } from '../wake';

const colors = controls.dark;
type Phase = 'listening' | 'thinking' | 'answered' | 'more';
const PHASES: Record<Phase, string> = {
  listening: 'Listening', thinking: 'One moment', answered: 'DayGoof', more: 'Anything else? Listening for a moment',
};

const PATIENCE = 12_000;  // a sleeping server must not keep me waiting after a Skip
const UNTOUCHED = 20_000;

/** Opens when the phone hears "Okay DayGoof", also over the lock screen. After a Skip, the secretary argues here. */
export default function WakeScreen() {
  const { top, bottom } = useSafeAreaInsets();
  const [phase, setPhase] = useState<Phase>('listening');
  const [said, setSaid] = useState('');
  const [reply, setReply] = useState('');
  const [moved, setMoved] = useState<Move[]>([]);
  const [canUndo, setCanUndo] = useState(false);
  const [choices, setChoices] = useState<string[]>([]);
  const { skip, title } = useLocalSearchParams<{ skip?: string; title?: string }>();
  const open = useRef(true);
  const offered = useRef(false);  // there are buttons to tap
  const round = useRef(0);  // which message this is, so the voice of an older one changes nothing
  const timer = useRef<ReturnType<typeof setTimeout>>(undefined);
  useKeepAwake();

  const ears = useEars(talk, problem => {
    if (!problem && !offered.current) return close();  // I said nothing more
    if (!problem) return rest();
    setReply(problem);
    setPhase('answered');
  });

  useEffect(() => {
    const start = setTimeout(() => {
      if (!skip) return ears.listen();  // the listener needs a moment to let go of the microphone
      pauseWake().catch(() => {});
      talk(`Skip ${title}`, skip);
    }, skip ? 0 : 250);
    return () => {
      open.current = false;
      clearTimeout(start);
      clearTimeout(timer.current);
      ears.cancel();
      hush();
      listenAgain().catch(() => {});
    };
  }, []);

  /** The buttons stay for a while. Then the screen closes, and my last word counts. */
  function rest() {
    setPhase('answered');
    clearTimeout(timer.current);
    timer.current = setTimeout(close, UNTOUCHED);
  }

  async function talk(text: string, skipped?: string) {
    const mine = ++round.current;
    clearTimeout(timer.current);
    if (skipped) timer.current = setTimeout(close, PATIENCE);
    setSaid(text);
    setChoices([]);
    offered.current = false;
    setReply('');
    setMoved([]);
    setPhase('thinking');
    const current = () => open.current && mine === round.current;
    const answer = await ask(text, { aloud: true, skip: skipped, open: current, onSpoken: async reply => {
      if (!current()) return;
      clearTimeout(timer.current);
      if (skip && !reply.text.endsWith('?')) return close();  // all is said, so back to my day
      if (!skip) ears.listen();
      else if (!(await ears.listenIfAllowed())) return rest();
      if (current()) setPhase('more');
    } });
    if (!current()) return;
    if (skipped && !answer.ok) return close();
    if (skipped) clearTimeout(timer.current);
    setChoices(answer.choices);
    offered.current = answer.choices.length > 0;
    setReply(answer.text);
    setMoved(answer.moves.slice(0, 4));
    setCanUndo(answer.changed && !answer.choices.length && !/^undo/i.test(text));
    setPhase(now => (now === 'thinking' ? 'answered' : now));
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
            <Pulse on={ears.hearing || phase === 'thinking'}>
              <Pressable onPress={ears.listen} disabled={phase === 'thinking'} accessibilityRole="button" accessibilityLabel="Speak"
                style={{ width: 72, height: 72, borderRadius: 36, backgroundColor: accent, alignItems: 'center', justifyContent: 'center' }}>
                <Icon name="mic" size={28} color={onAccent} />
              </Pressable>
            </Pulse>
          </View>
          <Text accessibilityLiveRegion="polite" style={[quiet(colors), { textAlign: 'center' }]}>{PHASES[phase]}</Text>
          <Text style={[words(colors, 20), { fontFamily: font.strong, textAlign: 'center', marginTop: 4 }]}>{ears.heard || said}</Text>
          <ScrollView style={{ flexGrow: 0 }}>
            {!!reply && <Text style={[words(colors, 16), { marginTop: 8 }]}>{reply}</Text>}
            {moved.map(m => (
              <View key={m.title} style={{ flexDirection: 'row', justifyContent: 'space-between', gap: 10, marginTop: 6, paddingVertical: 9, paddingHorizontal: 12, borderRadius: 12, borderWidth: 1, borderColor: colors.line, backgroundColor: colors.row }}>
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
                <Pressable key={choice} onPress={() => { ears.cancel(); hush(); talk(choice); }} accessibilityRole="button"
                  style={[button, { flex: 0 }, i === 0 && { backgroundColor: accent, borderColor: accent }]}>
                  <Text style={[words(colors), { fontFamily: font.strong }, i === 0 && { color: onAccent }]}>{choice}</Text>
                </Pressable>
              ))}
            </View>
          )}
          <View style={{ flexDirection: 'row', gap: 10, marginTop: 14 }}>
            {canUndo && <Pressable onPress={() => { ears.cancel(); hush(); talk('Undo'); }} accessibilityRole="button" style={button}><Text style={[words(colors), { fontFamily: font.strong }]}>Undo</Text></Pressable>}
            <Pressable onPress={close} accessibilityRole="button" style={button}><Text style={[words(colors), { fontFamily: font.strong }]}>Close</Text></Pressable>
          </View>
        </Glass>
      </View>
    </Scene>
  );
}
