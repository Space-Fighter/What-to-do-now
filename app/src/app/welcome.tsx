import { router } from 'expo-router';
import { useEffect, useRef, useState, type ReactNode } from 'react';
import { AppState, BackHandler, Image, Platform, Pressable, Text, View } from 'react-native';
import { playSound, resetAlarms, snooze, SOUNDS, stopSound, takeTestAnswer, testBlock } from '../alarms';
import { upcoming } from '../database';
import guides from '../guides.json';
import { Icon, type IconName } from '../Icon';
import { accent, font, useLook } from '../look';
import { Moving } from '../Moving';
import { Card, PlayRow, quiet, toast, Toasts, Toggle, words } from '../parts';
import { useProblems } from '../Problems';
import { startSampleDay } from '../sample';
import { saveSettings, useSettings } from '../settings';
import { Step } from '../Steps';
import { applyWake, canWake } from '../wake';
import type { Kind } from './setup';

const LAST = 5;

const ALLOW: Record<string, { gif: string; title: string; why: string; button: string }> = {
  notifications: { gif: 'allow-notifications', title: 'Let alarms appear', why: 'Without this, your phone hides them. DayGoof sends no ads.', button: 'Allow' },
  exact: { gif: 'allow-exact', title: 'Let it ring on time', why: 'Your phone may otherwise ring some minutes late.', button: 'Open the setting' },
  fullScreen: { gif: 'allow-fullscreen', title: 'Let it open when locked', why: 'So you can press Done without unlocking the phone.', button: 'Open the setting' },
  battery: { gif: 'allow-battery', title: 'Keep it awake', why: 'Battery saving can silence alarm apps. This stops that.', button: 'Allow' },
};

/** The first minutes with the app. Each page asks for one thing, and every page can be skipped. */
export default function WelcomeScreen() {
  const { welcomeStep } = useSettings();
  const step = Math.min(welcomeStep, LAST);
  const go = (to: number) => { saveSettings({ welcomeStep: to }); };

  useEffect(() => {
    if (step === 0) return;
    const pressed = BackHandler.addEventListener('hardwareBackPress', () => { go(step - 1); return true; });
    return () => pressed.remove();
  }, [step]);

  const Page = [Hello, Sound, Allow, Ring, Connect, Ready][step];
  return <><Page next={() => go(step + 1)} back={() => go(step - 1)} go={go} /><Toasts /></>;
}

type PageProps = { next: () => void; back: () => void; go: (step: number) => void };
const bar = (step: number) => ({ step, of: LAST });

async function finish(to: '/' | '/talk' = '/') {
  await saveSettings({ onboarded: true });
  router.replace(to);
}

function Hello({ next, go }: PageProps) {
  const { colors } = useLook();
  const lines: [IconName, string][] = [
    ['mic', 'Say what you want to do today'],
    ['clock', 'Claude makes the plan'],
    ['alarm', 'Your phone rings for each task'],
  ];
  return (
    <Step {...bar(0)} title="Hi, I’m DayGoof!" note="I look silly, but I get your day done."
      main={{ text: 'Get started', onPress: next }} other={{ text: 'I already have a server', onPress: () => go(4) }}>
      <Image source={require('../../assets/mascot.png')} accessible={false} resizeMode="contain" style={{ width: '100%', height: 210, marginBottom: 14 }} />
      <Card>
        {lines.map(([icon, text]) => (
          <View key={text} style={{ flexDirection: 'row', alignItems: 'center', gap: 14, minHeight: 46 }}>
            <Icon name={icon} color={colors.text} />
            <Text style={[words(colors, 16), { flex: 1, fontFamily: font.medium }]}>{text}</Text>
          </View>
        ))}
      </Card>
    </Step>
  );
}

function Sound({ next, back }: PageProps) {
  const { sound } = useSettings();
  const [playing, setPlaying] = useState('');
  const timer = useRef<ReturnType<typeof setTimeout>>(undefined);
  const hush = () => { clearTimeout(timer.current); stopSound().catch(() => {}); setPlaying(''); };
  useEffect(() => hush, []);

  async function hear(id: string) {
    const again = playing === id;
    hush();
    if (again) return;
    const length = await playSound(id);
    if (!length) return toast('This sound can’t be played here.');
    setPlaying(id);
    timer.current = setTimeout(hush, length);
  }
  async function choose(id: string) {
    await saveSettings({ sound: id });
    await resetAlarms(await upcoming());
  }

  return (
    <Step {...bar(1)} title="How should I ring?" note="Tap play to hear a sound. You can change it later in Settings."
      onBack={back} main={{ text: 'Sounds good', onPress: next }}>
      <Card>
        {SOUNDS.map(s => s.id === 'phone' && Platform.OS === 'ios' ? null : (
          <PlayRow key={s.id} name={s.name} chosen={s.id === sound} playing={playing === s.id} onChoose={() => choose(s.id)} onPlay={() => hear(s.id)} />
        ))}
      </Card>
    </Step>
  );
}

function Big({ icon, text }: { icon: IconName; text: string }) {
  const { colors } = useLook();
  return (
    <Card style={{ alignItems: 'center', paddingVertical: 34 }}>
      <View style={{ width: 84, height: 84, borderRadius: 42, backgroundColor: accent, alignItems: 'center', justifyContent: 'center' }}><Icon name={icon} size={44} color="#ffffff" /></View>
      <Text style={[words(colors, 17), { fontFamily: font.strong, marginTop: 14, textAlign: 'center' }]}>{text}</Text>
    </Card>
  );
}

function Allow({ next, back }: PageProps) {
  const { list, repair } = useProblems();
  const [later, setLater] = useState<string[]>([]);
  if (!list) return <Step {...bar(2)} title="One moment" note="Checking your phone." onBack={back} />;

  const open = list.filter(p => !later.includes(p));
  const problem = open[0];
  if (!problem) return (
    <Step {...bar(2)} title={list.length ? 'Almost everything is ready' : 'Your phone is ready'} onBack={back}
      note={list.length ? 'What you left out is on Today, as a red card.' : 'Everything DayGoof needs is allowed.'} main={{ text: 'Next', onPress: next }}>
      <Big icon={list.length ? 'alarm' : 'check'} text={list.length ? 'Some alarms may stay silent' : 'All set'} />
    </Step>
  );
  const it = ALLOW[problem] ?? { gif: 'allow-notifications', title: 'Allow alarms', why: 'Your phone needs your permission for this.', button: 'Allow' };
  return (
    <Step {...bar(2)} title={it.title} note={it.why} onBack={back}
      main={{ text: it.button, onPress: () => repair(problem) }}
      other={{ text: 'Not now', onPress: () => setLater([...later, problem]) }}>
      <Card><Moving key={problem} name={it.gif} says={it.why} /></Card>
      {open.length > 1 && <Left count={open.length} />}
    </Step>
  );
}

function Left({ count }: { count: number }) {
  const { colors } = useLook();
  return <Text style={[quiet(colors), { textAlign: 'center' }]}>{count} small steps. Then you never have to do this again.</Text>;
}

const SECONDS = Platform.OS === 'android' ? 10 : 60;  // an iPhone alarm needs at least a minute

function Ring({ next, back }: PageProps) {
  const { colors } = useLook();
  const [until, setUntil] = useState(0);
  const [now, setNow] = useState(Date.now());
  const [state, setState] = useState<'ready' | 'worked' | 'silent'>(() => (takeTestAnswer() ? 'worked' : 'ready'));

  useEffect(() => {
    const look = () => { setNow(Date.now()); if (takeTestAnswer()) setState('worked'); };
    const timer = setInterval(look, 500);
    const app = AppState.addEventListener('change', look);
    return () => { clearInterval(timer); app.remove(); };
  }, []);

  async function start() {
    setState('ready');
    await snooze(testBlock(), SECONDS / 60);
    setNow(Date.now());
    setUntil(Date.now() + SECONDS * 1000);
  }

  if (state === 'worked') return (
    <Step {...bar(3)} title="It works!" note="That’s how every task calls you. No task gets forgotten." onBack={back} main={{ text: 'Next', onPress: next }}>
      <Big icon="alarm" text="Your phone rings, even when it’s locked" />
    </Step>
  );
  if (state === 'silent') return (
    <Step {...bar(3)} title="Let’s fix that" note="Two things help almost always." onBack={back}
      main={{ text: 'Ring again', onPress: start }} other={{ text: 'Go on without it', onPress: next }}>
      <Card>
        <Text style={words(colors)}>1. Turn up the <Text style={{ fontFamily: font.strong }}>alarm volume</Text>. It has its own slider, next to the one for music.</Text>
        <Text style={[words(colors), { marginTop: 10 }]}>2. Go one page back and allow everything that is asked there.</Text>
      </Card>
    </Step>
  );
  const left = Math.ceil((until - now) / 1000);
  if (until && left > 0) return (
    <Step {...bar(3)} title="Lock your phone now" note="Press the button on the side, then wait.">
      <Card style={{ alignItems: 'center' }}>
        <Text maxFontSizeMultiplier={1} accessibilityLabel={`${left} seconds left`} style={{ fontFamily: font.bold, fontSize: 96, lineHeight: 124, color: colors.text, fontVariant: ['tabular-nums'] }}>{left}</Text>
      </Card>
    </Step>
  );
  if (until) return (
    <Step {...bar(3)} title="Did it ring?" note="It should be loud, and keep going until you press Done."
      main={{ text: 'Yes, it rang', onPress: () => setState('worked') }} other={{ text: 'No, nothing happened', onPress: () => { setUntil(0); setState('silent'); } }} />
  );
  return (
    <Step {...bar(3)} title="Hear it for real" note={`Tap the button, lock your phone, and it rings ${SECONDS === 60 ? 'in a minute' : `in ${SECONDS} seconds`}.`} onBack={back}
      main={{ text: SECONDS === 60 ? 'Ring in a minute' : `Ring in ${SECONDS} seconds`, onPress: start }} other={{ text: 'Skip this', onPress: next }}>
      <Card><Moving name="lock-and-ring" says="Tap the button, lock the phone, and answer the alarm." /></Card>
    </Step>
  );
}

function Connect({ back, go }: PageProps) {
  const { colors } = useLook();
  const { url } = useSettings();
  const ways: [Kind, IconName, string?][] = [['online', 'cloud', 'Best to start'], ['pc', 'server'], ['domain', 'globe']];

  async function sample() {
    await startSampleDay();
    go(LAST);
  }
  return (
    <Step {...bar(4)} title="Where should I think?" note="Claude plans your day on your own little server. Pick where it runs. I show you every step."
      onBack={back} main={url ? { text: 'Next', onPress: () => go(LAST) } : undefined} other={{ text: 'Later. Show me a sample day', onPress: sample }}>
      {ways.map(([kind, icon, tag]) => (
        <Card key={kind} style={tag ? { borderColor: accent, borderWidth: 2 } : undefined}>
          <Pressable onPress={() => router.push({ pathname: '/setup', params: { kind } })} accessibilityRole="button"
            style={{ flexDirection: 'row', alignItems: 'center', gap: 14, minHeight: 58 }}>
            <Icon name={icon} size={26} color={colors.text} />
            <View style={{ flex: 1 }}>
              {tag && <Text style={[words(colors, 12), { fontFamily: font.strong }]}>{tag}</Text>}
              <Text style={[words(colors, 16), { fontFamily: font.strong }]}>{guides[kind].title}</Text>
              <Text style={quiet(colors)}>{guides[kind].short}</Text>
            </View>
            <Icon name="next" color={colors.soft} />
          </Pressable>
        </Card>
      ))}
      <Card>
        <Pressable onPress={() => router.push('/connect')} accessibilityRole="button" style={{ flexDirection: 'row', alignItems: 'center', gap: 14, minHeight: 48 }}>
          <Icon name="check" size={26} color={colors.text} />
          <View style={{ flex: 1 }}>
            <Text style={[words(colors, 16), { fontFamily: font.strong }]}>My server already runs</Text>
            <Text style={quiet(colors)}>Scan its code with the camera, or type it in here.</Text>
          </View>
          <Icon name="next" color={colors.soft} />
        </Pressable>
      </Card>
    </Step>
  );
}

function Ready({ back }: PageProps) {
  const { colors } = useLook();
  const { url, wake } = useSettings();

  async function listen(on: boolean) {
    await saveSettings({ wake: on });
    if (await applyWake(true)) return;
    await saveSettings({ wake: false });
    toast('Please allow the microphone first.');
  }
  return (
    <Step {...bar(LAST)} title="You’re ready!" onBack={url ? undefined : back}
      note={url ? 'Tell me about your day, and I make the first plan.' : 'I made a sample day for you. The next task rings in about two minutes.'}
      main={url ? { text: 'Plan my day', onPress: () => finish('/talk') } : { text: 'Show my sample day', onPress: () => finish() }}
      other={url ? { text: 'Just look around', onPress: () => finish() } : undefined}>
      <Image source={require('../../assets/mascot.png')} accessible={false} resizeMode="contain" style={{ width: '100%', height: 170, marginBottom: 12 }} />
      {canWake && (
        <Card>
          <Toggle text="Listen for “Okay DayGoof”" on={wake} onChange={listen} />
          <Text style={quiet(colors)}>Then you can talk to me while the phone is locked. The phone listens by itself and sends nothing before it hears these words. It uses some battery.</Text>
        </Card>
      )}
    </Step>
  );
}
