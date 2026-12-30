import { router } from 'expo-router';
import { Pressable, Text, View } from 'react-native';
import guides from '../guides.json';
import { Icon, type IconName } from '../Icon';
import { font, useLook } from '../look';
import { Card, quiet, words } from '../parts';
import { Step } from '../Steps';

const WAYS = [['online', 'cloud'], ['pc', 'server'], ['domain', 'globe']] as const;

/** For people who run DayGoof themselves, with their own Claude plan. Nobody else needs this page. */
export default function OwnServerScreen() {
  const row = (title: string, note: string, icon: IconName, onPress: () => void) => <Row key={title} {...{ title, note, icon, onPress }} />;
  return (
    <Step step={0} of={1} title="Your own server" note="Run DayGoof yourself, with your own Claude plan. I show you every step."
      onBack={() => (router.canGoBack() ? router.back() : router.replace('/'))}>
      {WAYS.map(([kind, icon]) => row(guides[kind].title, guides[kind].short, icon, () => router.push({ pathname: '/setup', params: { kind } })))}
      {row('My server already runs', 'Scan its code with the camera, or type it in here.', 'check', () => router.push('/connect'))}
    </Step>
  );
}

function Row({ title, note, icon, onPress }: { title: string; note: string; icon: IconName; onPress: () => void }) {
  const { colors } = useLook();
  return (
    <Card>
      <Pressable onPress={onPress} accessibilityRole="button" style={{ flexDirection: 'row', alignItems: 'center', gap: 14, minHeight: 58 }}>
        <Icon name={icon} size={26} color={colors.text} />
        <View style={{ flex: 1 }}>
          <Text style={[words(colors, 16), { fontFamily: font.strong }]}>{title}</Text>
          <Text style={quiet(colors)}>{note}</Text>
        </View>
        <Icon name="next" color={colors.soft} />
      </Pressable>
    </Card>
  );
}
