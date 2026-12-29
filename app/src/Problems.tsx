import { useCallback, useEffect, useState } from 'react';
import { AppState, Linking, PermissionsAndroid, Platform, Text, View } from 'react-native';
import { fix, problems } from './alarms';
import { Icon } from './Icon';
import { font, useLook } from './look';
import { BigButton, Card, quiet, words } from './parts';

const WORDS: Record<string, string> = {
  notifications: 'DayGoof may not show alarms yet.',
  exact: 'Alarms may ring late.',
  fullScreen: 'The alarm can’t open over the lock screen.',
  battery: 'Battery saving may stop DayGoof in the background.',
};

/** Everything that could stop an alarm, checked again each time I come back to the app. Null means: not checked yet. */
export function useProblems() {
  const [list, setList] = useState<string[] | null>(null);

  const check = useCallback(() => { problems().then(setList).catch(() => setList(old => old ?? [])); }, []);
  useEffect(() => {
    check();
    const state = AppState.addEventListener('change', s => {
      if (s === 'active') check();
    });
    return () => state.remove();
  }, [check]);

  const repair = useCallback(async (problem: string) => {
    if (problem === 'notifications' && Platform.OS === 'android' && Platform.Version >= 33) {
      const answer = await PermissionsAndroid.request('android.permission.POST_NOTIFICATIONS');
      if (answer === 'granted') return check();
      if (answer === 'denied') return;
      return Linking.openSettings();
    }
    await fix(problem);
    check();
  }, [check]);

  return { list, repair };
}

/** Red cards for anything that could stop an alarm. Nothing to fix, nothing shown. */
export function Problems() {
  const { colors } = useLook();
  const { list, repair } = useProblems();

  return list?.map(problem => (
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
