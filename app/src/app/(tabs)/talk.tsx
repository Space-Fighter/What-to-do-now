import { router, useLocalSearchParams } from 'expo-router';
import { useEffect, useRef, useState, type ComponentRef } from 'react';
import { Keyboard, Pressable, ScrollView, Text, TextInput, useWindowDimensions, View } from 'react-native';
import { useSafeAreaInsets } from 'react-native-safe-area-context';
import { ask, loadLines, useLines, type Line } from '../../assistant';
import { Glass, Scene } from '../../Glass';
import { Icon } from '../../Icon';
import { accent, font, onAccent, useLook } from '../../look';
import { toast, words } from '../../parts';
import { Pulse } from '../../Pulse';
import { barTop, Title } from '../../Screen';
import { useEars } from '../../ears';
import { hush } from '../../voice';
import { listenAgain, pauseWake } from '../../wake';

const IDEAS = ['I’m late, move everything by 30 minutes', 'What’s next?', 'Plan my evening', 'I can’t focus after lunch'];

function Bubble({ line }: { line: Line }) {
  const { colors } = useLook();
  const mine = line.role === 'me';
  return (
    <View style={{ alignSelf: mine ? 'flex-end' : 'flex-start', maxWidth: '84%', marginBottom: 10 }}>
      <View style={{
        paddingVertical: 11, paddingHorizontal: 15, borderRadius: 18, borderWidth: 1,
        borderBottomLeftRadius: mine ? 18 : 5, borderBottomRightRadius: mine ? 5 : 18,
        borderColor: mine ? 'transparent' : colors.rim, backgroundColor: mine ? accent : colors.bar,
      }}>
        <Text selectable style={[words(colors), mine && { color: onAccent }]}>{line.text || 'Thinking…'}</Text>
      </View>
      {line.state === 'unsent' && (
        <Pressable onPress={() => ask(line.text, { again: line.id })} accessibilityRole="button" style={{ alignSelf: 'flex-end', minHeight: 44, justifyContent: 'center' }}>
          <Text style={[words(colors, 13), { fontFamily: font.strong }]}>Not sent. Tap to try again</Text>
        </Pressable>
      )}
    </View>
  );
}

export default function TalkScreen() {
  const { colors } = useLook();
  const { height } = useWindowDimensions();
  const { top, bottom } = useSafeAreaInsets();
  const lines = useLines();
  const [text, setText] = useState('');
  const [keyboard, setKeyboard] = useState(0);
  const list = useRef<ComponentRef<typeof ScrollView>>(null);
  const { listen: startNow } = useLocalSearchParams<{ listen?: string }>();
  const ears = useEars(
    heard => { ask(heard, { aloud: true }); },
    problem => { if (problem) toast(problem); });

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
    listen();
  }, [startNow]);

  // "Okay DayGoof" and this screen can't use the microphone at the same time.
  const used = useRef(false);
  async function listen() {
    hush();
    used.current = true;
    await pauseWake().catch(() => {});
    ears.listen();
  }
  useEffect(() => {
    if (ears.hearing || !used.current) return;
    used.current = false;
    listenAgain().catch(() => {});
  }, [ears.hearing]);

  function send(words: string) {
    if (!words.trim() || busy) return;
    hush();
    setText('');
    ask(words.trim());
  }

  const quick = last?.choices?.length ? last.choices
    : last?.needsYes ? ['Yes', 'No']
    : last?.changed ? ['Undo', ...IDEAS.slice(1)] : IDEAS;

  return (
    <Scene>
      <View style={{ flex: 1, paddingTop: top + 16, paddingBottom: keyboard ? keyboard + bottom + 10 : height - barTop(height, bottom) + 12 }}>
        <View style={{ paddingHorizontal: 16 }}><Title title="Talk" note="Tell me what to change, or send me a timetable" /></View>

        <ScrollView ref={list} style={{ flex: 1 }} contentContainerStyle={{ paddingHorizontal: 16, paddingBottom: 8, flexGrow: 1, justifyContent: 'flex-end' }}
          onContentSizeChange={() => list.current?.scrollToEnd({ animated: true })} keyboardShouldPersistTaps="handled" showsVerticalScrollIndicator={false}>
          {lines.length === 0 && <Bubble line={{ id: '', role: 'assistant', text: 'Hello! Tell me about your day, and I plan it. If something changes, just say so.' }} />}
          {lines.map(l => <Bubble key={l.id} line={l} />)}
        </ScrollView>

        {!busy && !ears.hearing && !text && (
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

        <Glass fixed kind="bottomBar" radius={29} style={{ marginHorizontal: 16, padding: 6, flexDirection: 'row', alignItems: 'flex-end', gap: 8 }}>
          <TextInput value={ears.hearing ? ears.heard : text} onChangeText={setText} editable={!ears.hearing} multiline maxLength={20_000}
            placeholder={ears.hearing ? 'Listening…' : 'Tell me what to change'} placeholderTextColor={colors.soft} accessibilityLabel="Message"
            style={{ flex: 1, minHeight: 46, maxHeight: 130, paddingLeft: 14, paddingRight: 6, paddingVertical: 11, fontFamily: font.normal, fontSize: 16, color: colors.text }} />
          {text ? (
            <Pressable onPress={() => send(text)} disabled={busy} accessibilityRole="button" accessibilityLabel="Send"
              style={{ width: 46, height: 46, borderRadius: 23, alignItems: 'center', justifyContent: 'center', backgroundColor: accent, opacity: busy ? 0.5 : 1 }}>
              <Icon name="up" color={onAccent} />
            </Pressable>
          ) : (
            <Pulse on={ears.hearing}>
              <Pressable onPress={listen} disabled={busy} accessibilityRole="button" accessibilityLabel={ears.hearing ? 'Stop listening' : 'Speak'}
                style={{ width: 46, height: 46, borderRadius: 23, alignItems: 'center', justifyContent: 'center', backgroundColor: accent, opacity: busy ? 0.5 : 1 }}>
                <Icon name="mic" color={onAccent} />
              </Pressable>
            </Pulse>
          )}
        </Glass>
      </View>
    </Scene>
  );
}
