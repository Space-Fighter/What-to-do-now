import { useKeepAwake } from 'expo-keep-awake';
import { router, useLocalSearchParams } from 'expo-router';
import * as Speech from 'expo-speech';
import { StatusBar } from 'expo-status-bar';
import { useEffect } from 'react';
import { BackHandler, Platform, Pressable, Text, View } from 'react-native';
import { useSafeAreaInsets } from 'react-native-safe-area-context';
import { leaveIfLocked, sentenceFor, snooze, stopRinging, testBlock, testWasAnswered } from '../alarms';
import { useBlock } from '../database';
import { answer } from '../sync';
import { isSample } from '../sample';
import { loadSettings } from '../settings';
import { Glass, Scene } from '../Glass';
import { Icon } from '../Icon';
import { accent, font, halo, onAccent } from '../look';
import { say } from '../voice';

export default function AlarmScreen() {
  const { id } = useLocalSearchParams<{ id: string }>();
  const planned = useBlock(id);
  const isTest = id === testBlock().id;
  const block = isTest ? testBlock() : planned;
  useKeepAwake();

  // On Android the ringing service speaks. On iPhone this screen does.
  useEffect(() => {
    if (block && Platform.OS === 'ios') say(sentenceFor(block));
  }, [block?.id]);

  // The back button must not hide an alarm that still rings.
  useEffect(() => {
    const back = BackHandler.addEventListener('hardwareBackPress', () => true);
    return () => back.remove();
  }, []);

  async function finishWith(action: string) {
    await stopRinging(id);
    Speech.stop();
    if (block) {
      if (action === 'snooze') await snooze(block, 10);  // first, so it can't get lost
      if (!isTest) await answer(id, action);
    }
    // The secretary may argue once. The skip already counts, whatever happens there.
    if (action === 'skip' && block && !isTest && !isSample(id) && (await loadSettings()).url) {
      return router.replace({ pathname: '/wake', params: { skip: id, title: block.title } });
    }
    if (isTest) testWasAnswered();
    if (isTest && router.canGoBack()) router.back();  // to the welcome or to Settings
    else router.replace('/');
    leaveIfLocked().catch(() => {});
  }

  /** Stops the ring and lets me say what I want instead. */
  async function tell() {
    await stopRinging(id);
    Speech.stop();
    router.replace({ pathname: '/talk', params: { listen: '1' } });
  }

  const { top, bottom } = useSafeAreaInsets();
  const shade = halo('dark');
  const round = { flex: 1, minHeight: 58, alignItems: 'center', justifyContent: 'center' } as const;
  const label = { fontFamily: font.strong, fontSize: 16, color: '#ffffff' };

  return (
    <Scene always="dark">
      <StatusBar style="light" />
      <View style={{ flex: 1, justifyContent: 'space-between', paddingHorizontal: 20, paddingTop: top + 48, paddingBottom: bottom + 24, backgroundColor: 'rgba(0,0,0,0.16)' }}>
        <View style={{ alignItems: 'center' }}>
          <Text maxFontSizeMultiplier={1} style={[{ fontFamily: font.bold, fontSize: 96, lineHeight: 112, letterSpacing: -3, color: '#ffffff' }, shade]}>{block?.start}</Text>
          <Text style={[{ fontFamily: font.strong, fontSize: 28, lineHeight: 38, textAlign: 'center', color: '#ffffff' }, shade]}>{block?.title ?? 'Time for your task'}</Text>
          {block && <Text style={[{ fontFamily: font.normal, fontSize: 16, lineHeight: 24, textAlign: 'center', color: '#ffffff' }, shade]}>{block.notes ?? `Until ${block.end}`}</Text>}
          <Glass fixed always="dark" kind="tight" radius={20} style={{ flexDirection: 'row', alignItems: 'center', gap: 8, marginTop: 20, paddingVertical: 9, paddingHorizontal: 16 }}>
            <Icon name="alarm" size={18} color="#ffffff" />
            <Text style={[label, { fontFamily: font.normal, fontSize: 14 }]}>Rings until you answer</Text>
          </Glass>
        </View>
        <View style={{ gap: 12 }}>
          <Pressable onPress={() => finishWith('done')} accessibilityRole="button"
            style={{ minHeight: 66, borderRadius: 33, backgroundColor: '#ffffff', alignItems: 'center', justifyContent: 'center', boxShadow: '0px 10px 26px rgba(0,0,0,0.35)' }}>
            <Text style={{ fontFamily: font.bold, fontSize: 20, color: '#111111' }}>Done</Text>
          </Pressable>
          <View style={{ flexDirection: 'row', gap: 12 }}>
            <Glass fixed always="dark" kind="tight" radius={29} style={{ flex: 1 }}>
              <Pressable onPress={() => finishWith('snooze')} accessibilityRole="button" style={round}><Text style={label}>Snooze 10 min</Text></Pressable>
            </Glass>
            <Glass fixed always="dark" kind="tight" radius={29} style={{ flex: 1 }}>
              <Pressable onPress={() => finishWith('skip')} accessibilityRole="button" style={round}><Text style={label}>Skip</Text></Pressable>
            </Glass>
          </View>
          <Pressable onPress={tell} accessibilityRole="button"
            style={{ minHeight: 58, borderRadius: 29, backgroundColor: accent, flexDirection: 'row', alignItems: 'center', justifyContent: 'center', gap: 8 }}>
            <Icon name="mic" color={onAccent} />
            <Text style={[label, { color: onAccent }]}>Tell me instead</Text>
          </Pressable>
        </View>
      </View>
    </Scene>
  );
}
