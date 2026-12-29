import { useState } from 'react';
import { Alert, Pressable, Text, View } from 'react-native';
import { fetchMemory, forget, type Memory } from './api';
import { Icon } from './Icon';
import { useLook } from './look';
import { Caption, Fold, quiet, toast, words } from './parts';

const DAYS = ['', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun'];

/** Everything DayPilot remembers about me. I can delete each part. */
export function MemoryCard({ connected }: { connected: boolean }) {
  return (
    <Fold title="What DayPilot remembers" icon="book" note={connected ? 'Look at it, or delete something' : 'Connect your server first'}>
      {connected ? <Remembered /> : <Nothing text="The memory is on your server." />}
    </Fold>
  );
}

function Nothing({ text }: { text: string }) {
  const { colors } = useLook();
  return <Text style={quiet(colors)}>{text}</Text>;
}

function Remembered() {
  const { colors } = useLook();
  const [memory, setMemory] = useState<Memory | null>(null);
  const [asked, setAsked] = useState(false);

  const load = () => fetchMemory().then(setMemory).catch(() => toast('I can’t reach your server.'));
  if (!asked) { setAsked(true); load(); }
  if (!memory) return <Nothing text="Loading…" />;

  const remove = (id: string, name: string) => Alert.alert('Forget this?', name, [
    { text: 'Keep it', style: 'cancel' },
    { text: 'Forget', style: 'destructive', onPress: () => forget(id).then(load).catch(() => toast('That didn’t work.')) },
  ]);
  const line = (id: string, name: string) => (
    <View key={id} style={{ flexDirection: 'row', alignItems: 'center', gap: 8 }}>
      <Text style={[words(colors, 14), { flex: 1 }]}>{name}</Text>
      <Pressable onPress={() => remove(id, name)} accessibilityRole="button" accessibilityLabel={`Forget ${name}`} style={{ width: 46, height: 46, alignItems: 'center', justifyContent: 'center' }}>
        <Icon name="bin" size={20} color={colors.soft} />
      </Pressable>
    </View>
  );

  const { facts, fixed_times, texts } = memory;
  if (facts.length + fixed_times.length + texts.length === 0) {
    return <Nothing text="Nothing yet. Tell it something in Talk, such as “I can’t focus after lunch”." />;
  }
  return <>
    {facts.map(f => line(f.id, f.fact))}
    {fixed_times.length > 0 && <Caption>Fixed times</Caption>}
    {fixed_times.map(f => line(f.id, `${DAYS[f.weekday]} ${f.start} to ${f.end}  ${f.title}`))}
    {texts.length > 0 && <Caption>Notes and texts</Caption>}
    {texts.map(t => line(t.id, t.title || t.begins))}
  </>;
}
