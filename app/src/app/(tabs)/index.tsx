import { router, useFocusEffect } from 'expo-router';
import { useCallback, useEffect, useState } from 'react';
import { AppState, Image, Pressable, Text, View } from 'react-native';
import { useBlocks, type Block } from '../../database';
import { Icon } from '../../Icon';
import { accent, controls, font, halo, useLook } from '../../look';
import { BigButton, Card, quiet, toast, words } from '../../parts';
import { Problems } from '../../Problems';
import { isSample, startSampleDay } from '../../sample';
import { Screen } from '../../Screen';
import { VoiceOffer } from '../../VoiceOffer';
import { saveSettings, useSettings } from '../../settings';
import { keyProblem } from '../../shared';
import { sync } from '../../sync';
import { clock, countdown, today, when } from '../../time';

const NAMES: Record<string, string> = {
  github_project: 'GitHub project', leetcode: 'LeetCode', contest: 'Contest',
  striver_dsa: 'Striver DSA', college: 'College', break: 'Break', other: 'Other',
};

const isNow = (b: Block, now: string) => !b.status && b.start <= now && now < b.end;

/** The large timer: how long the task of this moment still lasts, or when the next one starts. */
function Hero({ blocks }: { blocks: Block[] }) {
  const { colors, mode } = useLook();
  const [now, setNow] = useState(new Date());
  useEffect(() => {
    const timer = setInterval(() => setNow(new Date()), 1000);
    return () => clearInterval(timer);
  }, []);

  const time = clock(now);
  const current = blocks.find(b => isNow(b, time));
  const next = blocks.find(b => !b.status && b.start > time);
  const shown = current ?? next;
  if (!shown) return null;
  const shade = halo(mode);
  return (
    <View style={{ alignItems: 'center', paddingTop: 14, paddingBottom: 26 }}>
      <Text adjustsFontSizeToFit numberOfLines={1} maxFontSizeMultiplier={1}
        style={[{ fontFamily: font.bold, fontSize: controls.shape.timerSize, lineHeight: controls.shape.timerSize * 1.2, letterSpacing: -1.5, color: colors.text, fontVariant: ['tabular-nums'] }, shade]}>
        {countdown(now, current ? current.end : shown.start)}
      </Text>
      <Text style={[{ fontFamily: font.strong, fontSize: 22, textAlign: 'center', color: colors.text }, shade]}>{shown.title}</Text>
      <Text style={[words(colors), { color: colors.soft }, shade]}>{current ? `left, until ${current.end}` : `starts at ${shown.start}`}</Text>
    </View>
  );
}

function Task({ block, now }: { block: Block; now: boolean }) {
  const { colors } = useLook();
  return (
    <Card style={[{ flexDirection: 'row', alignItems: 'center', gap: 12 }, now && { borderColor: accent, borderWidth: 2 }]}>
      <View style={{ width: 52, opacity: block.status ? 0.65 : 1 }}>
        <Text style={[words(colors, 16), { fontFamily: font.strong, lineHeight: 21 }]}>{block.start}</Text>
        <Text style={quiet(colors)}>{block.end}</Text>
      </View>
      <View style={{ flex: 1, opacity: block.status ? 0.65 : 1 }}>
        <Text style={[words(colors), { fontFamily: font.strong }]}>{block.title}</Text>
        <Text style={quiet(colors)}>{block.notes ?? NAMES[block.category]}</Text>
      </View>
      {(block.status || now) && (
        <View style={{ flexDirection: 'row', alignItems: 'center', gap: 4 }}>
          {block.status === 'done' && <Icon name="check" size={16} color={colors.text} />}
          <Text style={[words(colors, 13), { fontFamily: font.strong }]}>{block.status === 'done' ? 'Done' : block.status ? 'Skipped' : 'Now'}</Text>
        </View>
      )}
    </Card>
  );
}

export default function TodayScreen() {
  const [now, setNow] = useState(new Date());
  const loaded = useBlocks(today(now));
  const blocks = loaded ?? [];
  const settings = useSettings();
  const { colors } = useLook();
  const [refreshing, setRefreshing] = useState(false);

  useEffect(() => {
    const timer = setInterval(() => setNow(new Date()), 10_000);
    const state = AppState.addEventListener('change', () => setNow(new Date()));
    return () => { clearInterval(timer); state.remove(); };
  }, []);

  // Something else may have changed the plan. If nothing did, the server only says "same".
  useFocusEffect(useCallback(() => { sync().catch(() => {}); }, []));

  async function refresh() {
    setRefreshing(true);
    await sync().catch(() => toast('No connection. Your saved plan stays.'));
    setRefreshing(false);
  }

  const sample = blocks.some(b => isSample(b.id));
  const note = sample ? 'A sample day, only on this phone'
    : !settings.url ? 'Not signed in yet'
    : settings.needsNewKey ? keyProblem(settings.url)
    : settings.lastSync ? `Last synced ${when(settings.lastSync)}` : 'Not synced yet. Pull down.';

  return (
    <Screen title="Today" note={note} refreshing={refreshing} onRefresh={refresh}>
      <Problems />
      <VoiceOffer />
      <Hero blocks={blocks} />
      {blocks.map(b => <Task key={b.id} block={b} now={isNow(b, clock(now))} />)}
      {loaded?.length === 0 && (
        <Card>
          <Image source={require('../../../assets/mascot.png')} accessible={false} resizeMode="contain" style={{ width: '100%', height: 150 }} />
          <Text style={[words(colors, 17), { fontFamily: font.strong }]}>No plan for today</Text>
          <Text style={[words(colors), { color: colors.soft }]}>
            {settings.url ? 'Open Talk and tell DayGoof about your day.'
              : 'Sign in, or try a sample day first. A sample task rings about two minutes later.'}
          </Text>
          {!settings.url && <BigButton text="Sign in" icon="person" onPress={async () => { await saveSettings({ welcomeStep: 4 }); router.push('/welcome'); }} />}
          {!settings.url && <BigButton text="Try a sample day" icon="alarm" onPress={startSampleDay} />}
        </Card>
      )}
      {sample && !settings.url && (
        <Pressable onPress={startSampleDay} accessibilityRole="button" style={{ minHeight: 48, alignItems: 'center', justifyContent: 'center' }}>
          <Text style={[words(colors, 14), { fontFamily: font.strong }]}>Start the sample day again</Text>
        </Pressable>
      )}
    </Screen>
  );
}
