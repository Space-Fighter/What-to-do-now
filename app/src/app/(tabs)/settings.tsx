import { router, useFocusEffect } from 'expo-router';
import { useCallback, useEffect, useRef, useState, type ReactNode } from 'react';
import { Image, Platform, Pressable, ScrollView, Text, View } from 'react-native';
import { playSound, resetAlarms, snooze, SOUNDS, stopSound, testBlock } from '../../alarms';
import { upcoming } from '../../database';
import { Icon } from '../../Icon';
import { accent, controls, font, PHOTOS, sceneName, useLook } from '../../look';
import { ownPhotoUri, pickPhoto } from '../../ownPhoto';
import { AccountCard } from '../../AccountCard';
import { BrainCard } from '../../BrainOffer';
import { CalendarCard } from '../../CalendarCard';
import { MemoryCard } from '../../MemoryCard';
import { YourClaude } from '../../YourClaude';
import { BigButton, Caption, Choices, Field, Fold, PlayRow, quiet, toast, Toggle, words } from '../../parts';
import { Screen } from '../../Screen';
import { Quiet } from '../../Steps';
import { saveSettings, useSettings, type Settings } from '../../settings';
import { SERVER, TESTING } from '../../shared';
import { connectTo } from '../../sync';
import { getVoice, isNatural, NATURAL, Native, removeVoice, useDownload } from '../../engine';
import { hush, say, useVoices } from '../../voice';
import { sizeOfVoice, VoiceProgress } from '../../VoiceOffer';
import { applyWake, canWake } from '../../wake';

/** The alarms carry the sound and the voice with them, so they are set again after a change. */
async function change(part: Partial<Settings>) {
  await saveSettings(part);
  await resetAlarms(await upcoming());
}

function Tile({ name, chosen, onPress, children }: { name: string; chosen: boolean; onPress: () => void; children: ReactNode }) {
  const { colors } = useLook();
  return (
    <Pressable onPress={onPress} accessibilityRole="radio" accessibilityState={{ checked: chosen }} style={{ width: 84 }}>
      <View style={{ width: 84, height: 112, borderRadius: 12, borderWidth: 3, borderColor: chosen ? accent : colors.line, backgroundColor: colors.row, overflow: 'hidden', alignItems: 'center', justifyContent: 'center' }}>{children}</View>
      <Text style={[words(colors, 13), { lineHeight: 17, textAlign: 'center', marginTop: 5 }]}>{name}</Text>
    </Pressable>
  );
}

export default function SettingsScreen() {
  const settings = useSettings();
  const { colors, mode, theme, scene } = useLook();
  const voices = useVoices();
  const download = useDownload();
  const [playing, setPlaying] = useState('');
  const timer = useRef<ReturnType<typeof setTimeout>>(undefined);
  const [server, setServer] = useState({ url: '', key: '' });
  const [connecting, setConnecting] = useState(false);

  useEffect(() => { setServer({ url: settings.url, key: settings.key }); }, [settings.url, settings.key]);

  const quietNow = useCallback(() => {
    clearTimeout(timer.current);
    hush();
    stopSound().catch(() => {});
    setPlaying('');
  }, []);
  useFocusEffect(useCallback(() => quietNow, [quietNow]));  // leaving the page ends the sound

  async function hearSound(id: string) {
    const again = playing === id;
    quietNow();
    if (again) return;
    const length = await playSound(id);
    if (!length) return toast('This sound can’t be played here.');
    setPlaying(id);
    timer.current = setTimeout(quietNow, length);
  }

  function hearVoice(id: string) {
    const again = playing === id;
    quietNow();
    if (again) return;
    setPlaying(id);
    say('It’s nine o’clock. LeetCode. Until ten.', () => setPlaying(now => (now === id ? '' : now)), id);
  }

  async function connect() {
    if (!server.url.trim() || !server.key.trim()) return toast('Fill in the address and the key first.');
    setConnecting(true);
    try {
      await connectTo(server.url, server.key, () => toast('The server is waking up. This can take a minute.'));
      toast('Connected. Your plan is on this phone.');
    } catch (e) {
      toast(e instanceof Error ? e.message : 'That didn’t work.');
    }
    setConnecting(false);
  }

  async function setWake(part: Partial<Settings>) {
    await saveSettings(part);
    if (!(await applyWake(true))) {
      await saveSettings({ wake: false });
      toast('Please allow the microphone first.');
    }
  }

  /** Each mode has its own background. */
  const setScene = (to: string) => saveSettings({ scene: { ...settings.scene, [mode]: to } });

  async function ownPhoto() {
    try {
      const others = Object.entries(settings.scene).filter(([m]) => m !== mode).map(([, s]) => s);
      const picked = await pickPhoto(others.includes(scene) ? undefined : scene);
      if (picked) await setScene(picked);
    } catch {
      toast('This picture can’t be read. Try another one.');
    }
  }

  async function testAlarm() {
    quietNow();
    await snooze(testBlock(), 1);
    toast('Lock your phone now. It rings in one minute.');
  }

  const natural = download.step === 'ready' && !!settings.fast?.speak;
  const mine = natural && isNatural(settings.voice) ? settings.voice ?? NATURAL[0].id : settings.voice;
  const voice = [...NATURAL, ...voices].find(v => v.id === mine);
  const [oldVoices, setOldVoices] = useState(false);
  const canBeNatural = !!Native && !(download.step === 'ready' && settings.fast && !settings.fast.speak);
  const sounds = SOUNDS.filter(s => Platform.OS === 'android' || s.id !== 'phone');

  return (
    <Screen title="Settings" note="Tap a card to open it">
      <AccountCard />
      {TESTING && <YourClaude />}

      <Fold title="Alarm sound" icon="bell" note={SOUNDS.find(s => s.id === settings.sound)?.name ?? ''} open>
        {Platform.OS === 'ios' && (
          <Choices all={['phone']} now={settings.sound} name={() => 'The iPhone’s own alarm sound'} onChoose={sound => change({ sound })} />
        )}
        {sounds.map(s => (
          <PlayRow key={s.id} name={s.name} chosen={s.id === settings.sound} playing={playing === s.id}
            onChoose={() => change({ sound: s.id })} onPlay={() => hearSound(s.id)} />
        ))}
      </Fold>

      <Fold title="Voice" icon="mic" note={canBeNatural && !natural ? 'Old voice. Tap to get the new ones' : `${voice?.name ?? 'Your phone’s voice'}, speed ${settings.rate}`}>
        {Native && <>
          <Text style={words(colors, 14)}>Natural voices</Text>
          {natural ? <View style={{ marginTop: 8 }}>
            {NATURAL.map(v => (
              <PlayRow key={v.id} name={v.name} chosen={v.id === mine} playing={playing === v.id}
                onChoose={() => change({ voice: v.id })} onPlay={() => hearVoice(v.id)} />
            ))}
            <Text style={quiet(colors)}>These voices are made by an AI on this phone. They are free and work without internet. Ears: Parakeet by NVIDIA (CC BY 4.0) or Moonshine. Voice: Supertonic 3.</Text>
          </View> : download.step === 'ready' && settings.fast ? (
            <Text style={quiet(colors)}>This phone is too slow for them, so its own voice speaks.{settings.fast.hear ? ' The better ears work.' : ''}</Text>
          ) : <>
            <Text style={quiet(colors)}>{download.why || `One download of ${sizeOfVoice()} MB, best over Wi-Fi. They also bring better ears for talking.`}</Text>
            <VoiceProgress />
            {['none', 'failed', 'ready'].includes(download.step) && <BigButton text={download.step === 'failed' ? 'Try again' : 'Get the natural voices'} onPress={getVoice} />}
          </>}
          {download.step === 'ready' && <Quiet text="Remove them from this phone" onPress={removeVoice} />}
          {!canBeNatural || oldVoices ? <Caption>The phone’s own voices</Caption>
            : <Quiet text="Show the phone’s old voices" onPress={() => setOldVoices(true)} />}
        </>}
        {(!canBeNatural || oldVoices) && <ScrollView nestedScrollEnabled style={{ maxHeight: 318 }}>
          {voices.map(v => (
            <PlayRow key={v.id} name={v.name} chosen={v.id === mine} playing={playing === v.id}
              onChoose={() => change({ voice: v.id })} onPlay={() => hearVoice(v.id)} />
          ))}
          {voices.length === 0 && <Text style={quiet(colors)}>No English voice found. Install one in the phone’s settings, under text-to-speech.</Text>}
        </ScrollView>}
        <Caption>Speaking speed</Caption>
        <Choices all={controls.speeds} now={settings.rate} onChoose={async rate => { quietNow(); await change({ rate }); say('This is how fast I speak.'); }} />
      </Fold>

      <BrainCard />

      <Fold title="Okay DayGoof" icon="lock" note={!canWake ? 'Not possible on iPhone' : !settings.wake ? 'Off' : settings.wakeCharging ? 'On while charging' : 'On, also when the phone is locked'}>
        {canWake ? <>
          <Toggle text="Listen for “Okay DayGoof”" on={settings.wake} onChange={wake => setWake({ wake })} />
          {settings.wake && <Toggle text="Only while charging" on={settings.wakeCharging} onChange={wakeCharging => setWake({ wakeCharging })} />}
          <Text style={quiet(colors)}>The phone itself listens for these two words. Nothing is sent before it hears them. Android shows a small microphone sign, and it uses some battery. After a restart, open DayGoof once. Anybody near the phone can speak to it.</Text>
        </> : <Text style={quiet(colors)}>Apple doesn’t let other apps listen for their own words.</Text>}
      </Fold>

      <Fold title="Look" icon="moon" note={`${mode === 'dark' ? 'Dark' : 'Light'}, ${sceneName(scene)}`}>
        <Choices all={['system', 'light', 'dark']} now={theme} name={t => t[0].toUpperCase() + t.slice(1)}
          onChoose={t => saveSettings({ theme: t as Settings['theme'] })} />
        <Caption>Pictures</Caption>
        <ScrollView horizontal showsHorizontalScrollIndicator={false} contentContainerStyle={{ gap: 10, paddingTop: 8 }}>
          <Tile name="My photo" chosen={scene.startsWith('own:')} onPress={ownPhoto}>
            {scene.startsWith('own:') ? <Image source={{ uri: ownPhotoUri(scene) }} style={{ width: '100%', height: '100%' }} />
              : <Icon name="plus" color={colors.text} />}
          </Tile>
          {controls.scenes.map(s => (
            <Tile key={s.id} name={s.name} chosen={s.id === scene} onPress={() => setScene(s.id)}>
              <Image source={PHOTOS[s.id]} resizeMethod="resize" style={{ width: '100%', height: '100%' }} />
            </Tile>
          ))}
        </ScrollView>
        <Caption>Colours</Caption>
        <View style={{ flexDirection: 'row', gap: 8, paddingTop: 8 }}>
          {controls.solids[mode].map(s => (
            <Pressable key={s.color} onPress={() => setScene(`solid:${s.color}`)} accessibilityRole="radio" accessibilityLabel={s.name}
              accessibilityState={{ checked: scene === `solid:${s.color}` }}
              style={{ flex: 1, maxWidth: 52, aspectRatio: 1, borderRadius: 26, borderWidth: 3, backgroundColor: s.color, borderColor: scene === `solid:${s.color}` ? accent : colors.line }} />
          ))}
        </View>
        <Caption>Boxes in Talk</Caption>
        <Choices all={['solid', 'glass']} now={settings.chatBox} name={c => (c === 'solid' ? (mode === 'dark' ? 'Dark' : 'White') : 'Liquid glass')}
          onChoose={chatBox => saveSettings({ chatBox })} />
        <View style={{ flexDirection: 'row', gap: 8, paddingTop: 10 }}>
          {[...controls.solids[mode]].map(s => (
            <Pressable key={s.color} onPress={() => saveSettings({ chatBox: s.color })} accessibilityRole="radio" accessibilityLabel={`${s.name} boxes`}
              accessibilityState={{ checked: settings.chatBox === s.color }}
              style={{ flex: 1, maxWidth: 52, aspectRatio: 1, borderRadius: 26, borderWidth: 3, backgroundColor: s.color, borderColor: settings.chatBox === s.color ? accent : colors.line }} />
          ))}
        </View>
      </Fold>

      <CalendarCard />
      <MemoryCard connected={!!settings.url} />

      {TESTING && settings.url !== SERVER && !!settings.url && <Fold title="My server" icon="server" note={settings.needsNewKey ? 'Key not accepted' : settings.lastSync ? 'Connected' : 'Not synced yet'}>
        <Field label="Server address" value={server.url} onChangeText={url => setServer(s => ({ ...s, url }))} placeholder="daygoof.onrender.com" keyboardType="url" />
        <Field label="Device key" value={server.key} onChangeText={key => setServer(s => ({ ...s, key }))} secureTextEntry />
        <BigButton text={connecting ? 'Connecting…' : 'Connect'} onPress={connect} />
        <Quiet text="Show me how, step by step" onPress={() => router.push({ pathname: '/setup', params: { kind: 'online' } })} />
      </Fold>}

      {TESTING && <BigButton text="Ring a test alarm" icon="alarm" onPress={testAlarm} />}
      <Quiet text="Show the welcome again" onPress={async () => { await saveSettings({ welcomeStep: 0 }); router.push('/welcome'); }} />
    </Screen>
  );
}
