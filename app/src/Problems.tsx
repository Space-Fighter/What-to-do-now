import { useEffect, useState } from 'react';
import { AppState, Linking, PermissionsAndroid, Platform, Text, View } from 'react-native';
import { fix, problems } from './alarms';
import { Icon } from './Icon';
import { font, useLook } from './look';
import { BigButton, Card, quiet, words } from './parts';

const WORDS: Record<string, string> = {
  notifications: 'DayPilot may not show alarms yet.',
  exact: 'Alarms may ring late.',
  fullScreen: 'The alarm can’t open over the lock screen.',
  battery: 'Battery saving may stop DayPilot in the background.',
};

/** Red cards for anything that could stop an alarm. Nothing to fix, nothing shown. */
export function Problems() {
  const { colors } = useLook();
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
    <Card key={problem} style={{ borderColor: '#ff6b57', borderWidth: 2 }}>
      <View style={{ flexDirection: 'row', alignItems: 'center', gap: 12 }}>
        <Icon name="warning" color={colors.text} />
        <View style={{ flex: 1 }}>
          <Text style={[words(colors), { fontFamily: font.strong }]}>{WORDS[problem] ?? problem}</Text>
          <Text style={quiet(colors)}>An alarm might not reach you until this is fixed.</Text>
        </View>
      </View>
      <BigButton text="Fix it" onPress={() => repair(problem)} />
    </Card>
  ));
}
