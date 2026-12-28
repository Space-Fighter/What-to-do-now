import type { Voice } from 'expo-speech';
import { useEffect, useState } from 'react';
import { ScrollView, Text, TextInput, View } from 'react-native';
import { snooze } from '../../alarms';
import { ChunkyButton } from '../../ChunkyButton';
import { Screen } from '../../Screen';
import { loadSettings, saveSettings, type Settings } from '../../settings';
import { sync } from '../../sync';
import { body, coral, gray, leaf, line, sky, slate, strong, sun } from '../../theme';
import { clock, today } from '../../time';
import { englishVoices, say } from '../../voice';

const SPEEDS = [0.8, 0.9, 1, 1.1, 1.2];
const field = { fontFamily: body, fontSize: 17, borderWidth: 3, borderColor: line, borderRadius: 14, padding: 14, color: slate };
const label = { fontFamily: strong, fontSize: 15, color: slate, marginTop: 20, marginBottom: 6 };
const next = <T,>(list: T[], now: T) => list[(list.indexOf(now) + 1) % list.length];

export default function SettingsScreen() {
  const [settings, setSettings] = useState<Settings>();
  const [voices, setVoices] = useState<Voice[]>([]);
  const [news, setNews] = useState('');

  useEffect(() => {
    loadSettings().then(setSettings);
    englishVoices().then(setVoices).catch(() => {});
  }, []);
  if (!settings) return null;

  async function change(part: Partial<Settings>) {
    setSettings(s => ({ ...s!, ...part }));
    await saveSettings(part);
  }

  async function connect() {
    setNews('Connecting...');
    try {
      await saveSettings({ etag: '' });
      await sync();
      setNews('Connected. Your plan is on this phone.');
    } catch (e) {
      setNews(e instanceof Error ? e.message : 'That didn’t work.');
    }
  }

  async function testAlarm() {
    await snooze({
      id: '00000000-0000-4000-8000-000000000000', day: today(), start: clock(), end: clock(),
      title: 'This is a test alarm', category: 'other', notes: null, status: null,
    }, 1);
    setNews('Lock your phone now. It rings in one minute.');
  }

  const voice = voices.find(v => v.identifier === settings.voice) ?? voices[0];

  return (
    <Screen title="Settings">
      <ScrollView keyboardShouldPersistTaps="handled">
        <Text style={label}>Server address</Text>
        <TextInput
          value={settings.url}
          onChangeText={url => change({ url: url.trim().replace(/\/+$/, '') })}
          placeholder="https://your-name.duckdns.org"
          autoCapitalize="none" autoCorrect={false} keyboardType="url"
          style={field}
        />
        <Text style={label}>Device key</Text>
        <TextInput
          value={settings.key}
          onChangeText={key => change({ key: key.trim() })}
          autoCapitalize="none" autoCorrect={false} secureTextEntry
          style={field}
        />
        <View style={{ height: 18 }} />
        <ChunkyButton text="Connect" color={leaf} onPress={connect} />
        <Text style={{ fontFamily: body, fontSize: 16, color: news.startsWith('Server') || news.startsWith('Token') ? coral.edge : gray, marginTop: 10 }}>{news}</Text>

        <Text style={label}>Voice: {voice?.name ?? 'the phone’s own'}</Text>
        <View style={{ gap: 16, paddingTop: 5 }}>
          {voices.length > 1 && (
            <ChunkyButton text="Next voice" color={sky} onPress={async () => {
              await change({ voice: next(voices, voice)!.identifier });
              say('Hello! I will wake you up for your next task.');
            }} />
          )}
          <ChunkyButton text={`Speed ${settings.rate}`} color={sky} onPress={async () => {
            await change({ rate: next(SPEEDS, settings.rate)! });
            say('This is how fast I speak.');
          }} />
          <ChunkyButton text="Ring a test alarm" color={sun} onPress={testAlarm} />
        </View>
        <View style={{ height: 40 }} />
      </ScrollView>
    </Screen>
  );
}
