import { useFocusEffect } from 'expo-router';
import { useCallback, useEffect, useRef, useState } from 'react';
import { Image, Platform, Pressable, ScrollView, Text, TextInput, View, type TextInputProps } from 'react-native';
import { playSound, resetAlarms, snooze, SOUNDS, stopSound, testBlock } from '../../alarms';
import { upcoming } from '../../database';
import { accent, controls, font, PHOTOS, useLook } from '../../look';
import { MemoryCard } from '../../MemoryCard';
import { BigButton, Caption, Choices, Fold, PlayRow, quiet, toast, Toggle, words } from '../../parts';
import { Screen } from '../../Screen';
import { saveSettings, useSettings, type Settings } from '../../settings';
import { sync } from '../../sync';
import { hush, say, useVoices } from '../../voice';
import { applyWake, canWake } from '../../wake';

function Field({ label, ...input }: TextInputProps & { label: string }) {
  const { colors } = useLook();
  return (
    <View style={{ marginTop: 10 }}>
      <Text style={quiet(colors)}>{label}</Text>
      <TextInput {...input} accessibilityLabel={label} autoCapitalize="none" autoCorrect={false} placeholderTextColor={colors.soft}
        style={{ height: 48, marginTop: 4, paddingHorizontal: 12, borderWidth: 1, borderColor: colors.line, borderRadius: 10, backgroundColor: colors.row, fontFamily: font.normal, fontSize: 16, color: colors.text }} />
    </View>
  );
}

/** The alarms carry the sound and the voice with them, so they are set again after a change. */
async function change(part: Partial<Settings>) {
  await saveSettings(part);
  await resetAlarms(await upcoming());
}

export default function SettingsScreen() {
  const settings = useSettings();
  const { colors, mode, theme, scene } = useLook();
  const voices = useVoices();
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
    const url = server.url.trim().replace(/\/+$/, ''), key = server.key.trim();
    if (!url || !key) return toast('Fill in the address and the key first.');
    setConnecting(true);
    try {
      await saveSettings({ url, key, etag: '' });
      await sync();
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

  async function testAlarm() {
    quietNow();
    await snooze(testBlock(), 1);
    toast('Lock your phone now. It rings in one minute.');
  }

  const voice = voices.find(v => v.id === settings.voice);
  const sounds = SOUNDS.filter(s => Platform.OS === 'android' || s.id !== 'phone');

  return (
    <Screen title="Settings" note="Tap a card to open it">
      <Fold title="Alarm sound" icon="bell" note={SOUNDS.find(s => s.id === settings.sound)?.name ?? ''} open>
        {Platform.OS === 'ios' && (
          <Choices all={['phone']} now={settings.sound} name={() => 'The iPhone’s own alarm sound'} onChoose={sound => change({ sound })} />
        )}
        {sounds.map(s => (
          <PlayRow key={s.id} name={s.name} chosen={s.id === settings.sound} playing={playing === s.id}
            onChoose={() => change({ sound: s.id })} onPlay={() => hearSound(s.id)} />
        ))}
      </Fold>

      <Fold title="Voice" icon="mic" note={`${voice?.name ?? 'Your phone’s voice'}, speed ${settings.rate}`}>
        <ScrollView nestedScrollEnabled style={{ maxHeight: 318 }}>
          {voices.map(v => (
            <PlayRow key={v.id} name={v.name} chosen={v.id === settings.voice} playing={playing === v.id}
              onChoose={() => change({ voice: v.id })} onPlay={() => hearVoice(v.id)} />
          ))}
          {voices.length === 0 && <Text style={quiet(colors)}>No English voice found. Install one in the phone’s settings, under text-to-speech.</Text>}
        </ScrollView>
        <Caption>Speaking speed</Caption>
        <Choices all={controls.speeds} now={settings.rate} onChoose={async rate => { quietNow(); await change({ rate }); say('This is how fast I speak.'); }} />
      </Fold>

      <Fold title="Okay DayPilot" icon="lock" note={!canWake ? 'Not possible on iPhone' : !settings.wake ? 'Off' : settings.wakeCharging ? 'On while charging' : 'On, also when the phone is locked'}>
        {canWake ? <>
          <Toggle text="Listen for “Okay DayPilot”" on={settings.wake} onChange={wake => setWake({ wake })} />
          {settings.wake && <Toggle text="Only while charging" on={settings.wakeCharging} onChange={wakeCharging => setWake({ wakeCharging })} />}
          <Text style={quiet(colors)}>The phone itself listens for these two words. Nothing is sent before it hears them. Android shows a small microphone sign, and it uses some battery. After a restart, open DayPilot once. Anybody near the phone can speak to it.</Text>
        </> : <Text style={quiet(colors)}>Apple doesn’t let other apps listen for their own words.</Text>}
      </Fold>

      <Fold title="Look" icon="moon" note={`${mode === 'dark' ? 'Dark' : 'Light'}, ${controls.scenes.find(s => s.id === scene)?.name}`}>
        <Choices all={['system', 'light', 'dark']} now={theme} name={t => t[0].toUpperCase() + t.slice(1)}
          onChoose={t => saveSettings({ theme: t as Settings['theme'] })} />
        <Caption>Background</Caption>
        <ScrollView horizontal showsHorizontalScrollIndicator={false} contentContainerStyle={{ gap: 10, paddingTop: 8 }}>
          {controls.scenes.map(s => (
            <Pressable key={s.id} onPress={() => saveSettings({ scene: { ...settings.scene, [mode]: s.id } })}
              accessibilityRole="radio" accessibilityState={{ checked: s.id === scene }} style={{ width: 84 }}>
              <Image source={PHOTOS[s.id]} style={{ width: 84, height: 112, borderRadius: 12, borderWidth: 3, borderColor: s.id === scene ? accent : colors.line }} />
              <Text style={[words(colors, 13), { lineHeight: 17, textAlign: 'center', marginTop: 5 }]}>{s.name}</Text>
            </Pressable>
          ))}
        </ScrollView>
      </Fold>

      <MemoryCard connected={!!settings.url} />

      <Fold title="Server" icon="server" note={!settings.url ? 'Not connected yet' : settings.needsNewKey ? 'Key not accepted' : settings.lastSync ? 'Connected' : 'Not synced yet'}>
        <Field label="Server address" value={server.url} onChangeText={url => setServer(s => ({ ...s, url }))} placeholder="https://your-name.duckdns.org" keyboardType="url" />
        <Field label="Device key" value={server.key} onChangeText={key => setServer(s => ({ ...s, key }))} secureTextEntry />
        <BigButton text={connecting ? 'Connecting…' : 'Connect'} onPress={connect} />
      </Fold>

      <BigButton text="Ring a test alarm" icon="alarm" onPress={testAlarm} />
    </Screen>
  );
}
