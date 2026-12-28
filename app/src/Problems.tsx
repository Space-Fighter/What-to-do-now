import { useEffect, useState } from 'react';
import { AppState, Linking, PermissionsAndroid, Platform, Text, View } from 'react-native';
import { fix, problems } from './alarms';
import { ChunkyButton } from './ChunkyButton';
import { body, coral, heading } from './theme';

const WORDS: Record<string, string> = {
  notifications: 'DayPilot may not show alarms yet.',
  exact: 'Alarms may ring late.',
  fullScreen: 'The alarm can’t open over the lock screen.',
  battery: 'Battery saving may stop DayPilot in the background.',
};

/** Red cards for anything that could stop an alarm. Nothing to fix, nothing shown. */
export function Problems() {
  const [list, setList] = useState<string[]>([]);

  useEffect(() => {
    const check = () => { problems().then(setList).catch(() => {}); };
    check();
    const state = AppState.addEventListener('change', s => {
      if (s === 'active') check();
    });
    return () => state.remove();
  }, []);

  async function repair(problem: string) {
    if (problem === 'notifications' && Platform.OS === 'android' && Platform.Version >= 33) {
      const answer = await PermissionsAndroid.request('android.permission.POST_NOTIFICATIONS');
      if (answer === 'granted') return setList(await problems());
      if (answer === 'denied') return;
      return Linking.openSettings();
    }
    await fix(problem);
  }

  return list.map(problem => (
    <View key={problem} style={{ borderWidth: 3, borderColor: coral.face, borderRadius: 18, padding: 16, gap: 14, marginBottom: 14 }}>
      <Text style={{ fontFamily: heading, fontSize: 18, color: coral.edge }}>{WORDS[problem] ?? problem}</Text>
      <Text style={{ fontFamily: body, fontSize: 15 }}>An alarm might not reach you until this is fixed.</Text>
      <ChunkyButton text="Fix it" color={coral} onPress={() => repair(problem)} />
    </View>
  ));
}
