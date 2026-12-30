import { router } from 'expo-router';
import { Pressable, Text, View } from 'react-native';
import { Icon } from './Icon';
import { font, useLook } from './look';
import { Card, quiet, toast, words } from './parts';

/** Leads to the page with everything that DayGoof knows about me. */
export function MemoryCard({ connected }: { connected: boolean }) {
  const { colors } = useLook();
  return (
    <Card>
      <Pressable onPress={() => (connected ? router.push('/knows') : toast('Please sign in first.'))} accessibilityRole="button"
        style={{ flexDirection: 'row', alignItems: 'center', gap: 12, minHeight: 44 }}>
        <Icon name="book" color={colors.text} />
        <View style={{ flex: 1 }}>
          <Text style={[words(colors), { fontFamily: font.medium }]}>What DayGoof knows about me</Text>
          <Text numberOfLines={1} style={quiet(colors)}>{connected ? 'Timetable, facts, notes and photos' : 'Sign in first'}</Text>
        </View>
        <Icon name="next" color={colors.text} />
      </Pressable>
    </Card>
  );
}
