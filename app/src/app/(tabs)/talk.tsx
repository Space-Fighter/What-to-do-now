import { router, useFocusEffect, useLocalSearchParams } from 'expo-router';
import { useCallback, useEffect, useRef, useState, type ComponentRef, type ReactNode } from 'react';
import { Keyboard, Pressable, ScrollView, Text, TextInput, useWindowDimensions, View } from 'react-native';
import { useSafeAreaInsets } from 'react-native-safe-area-context';
import { ask, loadLines, useLines, type Line } from '../../assistant';
import { Moves, PlanCard, QuestionCard, Steps } from '../../Cards';
import { Glass, Scene } from '../../Glass';
import { Icon } from '../../Icon';
import { accent, font, onAccent, useChatLook } from '../../look';
import { quiet, toast, words } from '../../parts';
import { Pulse } from '../../Pulse';
import { barTop, Title } from '../../Screen';
import { useConversation, type Phase } from '../../conversation';
import { warmUp } from '../../engine';
import { TESTING } from '../../shared';
import { hush } from '../../voice';
import { VoiceOffer } from '../../VoiceOffer';
import { BrainOffer, useNeedsBrain } from '../../BrainOffer';
import { warmBrain } from '../../brain';
import { useSettings } from '../../settings';
import { AskYourClaude, useAccount } from '../../YourClaude';

const IDEAS = ['I’m late, move everything by 30 minutes', 'What’s next?', 'Plan my evening', 'I can’t focus after lunch'];

const QUICK = ['What’s next?', 'I’m 30 minutes late', 'Done', 'Undo'];  // these need no AI

const PHASES: Record<Phase, string> = {
  off: '', resting: '', listening: 'Listening. Just talk', thinking: 'One moment', speaking: 'Speaking. You can interrupt me',
};
const PATIENCE = 45_000;

const inputBar = { marginHorizontal: 16, padding: 6, flexDirection: 'row', alignItems: 'flex-end', gap: 8 } as const;

/** The box at the bottom: solid, or real glass if I chose that. */
function InputBar({ children }: { children: ReactNode }) {
  const { colors, glass } = useChatLook();
  return glass ? <Glass fixed kind="bottomBar" radius={29} style={inputBar}>{children}</Glass>
    : <View style={[inputBar, { borderRadius: 29, borderWidth: 1, borderColor: colors.line, backgroundColor: colors.bar }]}>{children}</View>;
}

function Bubble({ line, last, send }: { line: Line; last?: boolean; send?: (words: string) => void }) {
  const { colors } = useChatLook();
  const mine = line.role === 'me';
  const cards = !!last && !line.state && !!line.questions?.length && (line.answers?.length ?? 0) < line.questions.length;
  if (cards) return <QuestionCard questions={line.questions!} answers={line.answers ?? []} send={send!} />;
  return (
    <View style={{ alignSelf: mine ? 'flex-end' : 'flex-start', maxWidth: line.plan?.length ? '100%' : '84%', marginBottom: 10 }}>
      <Steps steps={line.steps} working={line.state === 'writing'} />
      <View style={{
        paddingVertical: 11, paddingHorizontal: 15, borderRadius: 18, borderWidth: 1,
        borderBottomLeftRadius: mine ? 18 : 5, borderBottomRightRadius: mine ? 5 : 18,
        borderColor: mine ? 'transparent' : colors.rim, backgroundColor: mine ? accent : colors.bar,
      }}>
        <Text selectable style={[words(colors), mine && { color: onAccent }]}>{line.text || 'Thinking…'}</Text>
      </View>
      <Moves moves={line.moves} />
      {!!line.plan?.length && <PlanCard plan={line.plan} send={last && !line.state ? send : undefined} />}
      {line.state === 'unsent' && (
        <Pressable onPress={() => ask(line.text, { again: line.id })} accessibilityRole="button" style={{ alignSelf: 'flex-end', minHeight: 44, justifyContent: 'center' }}>
          <Text style={[words(colors, 13), { fontFamily: font.strong }]}>Not sent. Tap to try again</Text>
        </Pressable>
      )}
    </View>
  );
}

export default function TalkScreen() {
  const { colors } = useChatLook();
  const { height } = useWindowDimensions();
  const { top, bottom } = useSafeAreaInsets();
  const lines = useLines();
  const [text, setText] = useState('');
  const [keyboard, setKeyboard] = useState(0);
  const list = useRef<ComponentRef<typeof ScrollView>>(null);
  const { listen: startNow } = useLocalSearchParams<{ listen?: string }>();
  const talk = useConversation({
    send: (words, turn) => ask(words, { aloud: true, ...turn }),
    patience: () => PATIENCE,
    ended: (why, words) => { if (why === 'problem') toast(words); },
  });
  const talking = talk.phase !== 'off';
  const [me] = useAccount();
  const { brain } = useSettings();
  const ownClaude = me?.thinks === false && !brain;
  const needsBrain = useNeedsBrain();

  const last = lines.at(-1);
  const busy = last?.state === 'writing';

  useEffect(() => { loadLines().catch(() => {}); }, []);
  useEffect(() => {
    const open = Keyboard.addListener('keyboardDidShow', e => setKeyboard(e.endCoordinates.height));
    const shut = Keyboard.addListener('keyboardDidHide', () => setKeyboard(0));
    return () => { open.remove(); shut.remove(); };
  }, []);
  useEffect(() => {
    if (!startNow) return;
    router.setParams({ listen: undefined });
    talk.start();
  }, [startNow]);
  useFocusEffect(useCallback(() => {
    warmUp();
    warmBrain().catch(() => {});
    return () => talk.stop();  // another page: the microphone closes
  }, []));

  function send(words: string) {
    if (!words.trim()) return;
    if (talking) return talk.say(words.trim());
    if (busy) return;
    hush();
    setText('');
    ask(words.trim());
  }

  const quick = last?.questions?.length || last?.plan?.length ? []  // the cards have their own buttons
    : last?.choices?.length ? last.choices
    : last?.needsYes ? ['Yes', 'No']
    : ownClaude ? QUICK
    : last?.changed ? ['Undo', ...IDEAS.slice(1)] : IDEAS;

  return (
    <Scene>
      <View style={{ flex: 1, paddingTop: top + 16, paddingBottom: keyboard ? keyboard + bottom + 10 : height - barTop(height, bottom) + 12 }}>
        <View style={{ paddingHorizontal: 16 }}><Title title="Talk" note="Tell me what to change, or add a photo of a timetable" /></View>

        <ScrollView ref={list} style={{ flex: 1 }} contentContainerStyle={{ paddingHorizontal: 16, paddingBottom: 8, flexGrow: 1, justifyContent: 'flex-end' }}
          onContentSizeChange={() => list.current?.scrollToEnd({ animated: true })} keyboardShouldPersistTaps="handled" showsVerticalScrollIndicator={false}>
          {lines.length === 0 && <Bubble line={{ id: '', role: 'assistant', text: 'Hello! Tell me about your day, and I plan it. If something changes, just say so.' }} />}
          {lines.map(l => <Bubble key={l.id} line={l} last={l === last} send={send} />)}
        </ScrollView>

        {TESTING && ownClaude && !talking && !keyboard ? <AskYourClaude me={me} onConnect={() => router.push('/settings')} /> : needsBrain ? <BrainOffer solid /> : <VoiceOffer solid />}
        {!busy && !text && quick.length > 0 && (
          <ScrollView horizontal showsHorizontalScrollIndicator={false} keyboardShouldPersistTaps="handled"
            style={{ flexGrow: 0, marginBottom: 10 }} contentContainerStyle={{ gap: 8, paddingHorizontal: 16 }}>
            {quick.map(q => (
              <Pressable key={q} onPress={() => send(q)} accessibilityRole="button"
                style={{ minHeight: 44, justifyContent: 'center', paddingHorizontal: 15, borderRadius: 22, borderWidth: 1, borderColor: colors.rim, backgroundColor: colors.bar }}>
                <Text style={words(colors, 14)}>{q}</Text>
              </Pressable>
            ))}
          </ScrollView>
        )}

        <InputBar>
          {!talking && (
            <Pressable onPress={() => router.push('/photo')} accessibilityRole="button" accessibilityLabel="Add a photo of a timetable or a notice"
              style={{ width: 46, height: 46, alignItems: 'center', justifyContent: 'center' }}>
              <Icon name="photo" color={colors.text} />
            </Pressable>
          )}
          {talking ? (
            <View accessibilityLiveRegion="polite" style={{ flex: 1, minHeight: 46, justifyContent: 'center', paddingHorizontal: 14 }}>
              {!!talk.words && <Text numberOfLines={3} style={words(colors, 16)}>{talk.words}</Text>}
              <Text style={quiet(colors)}>{PHASES[talk.phase]}</Text>
            </View>
          ) : <TextInput value={text} onChangeText={setText} multiline maxLength={20_000}
            placeholder="Tell me what to change" placeholderTextColor={colors.soft} accessibilityLabel="Message"
            style={{ flex: 1, minHeight: 46, maxHeight: 130, paddingLeft: 2, paddingRight: 6, paddingVertical: 11, fontFamily: font.normal, fontSize: 16, color: colors.text }} />}
          {text && !talking ? (
            <Pressable onPress={() => send(text)} disabled={busy} accessibilityRole="button" accessibilityLabel="Send"
              style={{ width: 46, height: 46, borderRadius: 23, alignItems: 'center', justifyContent: 'center', backgroundColor: accent, opacity: busy ? 0.5 : 1 }}>
              <Icon name="up" color={onAccent} />
            </Pressable>
          ) : (
            <Pulse on={talk.phase === 'listening'}>
              <Pressable onPress={() => { talking ? talk.stop() : talk.start(); }} disabled={busy && !talking} accessibilityRole="button" accessibilityLabel={talking ? 'End the conversation' : 'Talk'}
                style={{ width: 46, height: 46, borderRadius: 23, alignItems: 'center', justifyContent: 'center', backgroundColor: accent, opacity: busy && !talking ? 0.5 : 1 }}>
                <Icon name={talking ? 'stop' : 'mic'} color={onAccent} />
              </Pressable>
            </Pulse>
          )}
        </InputBar>
      </View>
    </Scene>
  );
}
