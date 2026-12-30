import { router, useFocusEffect } from 'expo-router';
import { useCallback, useState, type ReactNode } from 'react';
import { Alert, Image, Modal, Pressable, ScrollView, Text, View } from 'react-native';
import { useSafeAreaInsets } from 'react-native-safe-area-context';
import { fetchMemory, fetchText, forget, Refused, saveFact, type Memory } from '../api';
import { Icon, type IconName } from '../Icon';
import { keptPhotos, removePhoto } from '../kept';
import { font, useLook } from '../look';
import { BigButton, Card, Field, quiet, toast, words } from '../parts';
import { Step } from '../Steps';
import { when } from '../time';

const DAYS = ['', 'Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday'];

function Group({ title, icon, none, count, children }: { title: string; icon: IconName; none: string; count: number; children?: ReactNode }) {
  const { colors } = useLook();
  return (
    <Card>
      <View style={{ flexDirection: 'row', alignItems: 'center', gap: 12, minHeight: 36 }}>
        <Icon name={icon} color={colors.text} />
        <Text accessibilityRole="header" style={[words(colors, 16), { flex: 1, fontFamily: font.strong }]}>{title}</Text>
        {count > 0 && <Text style={quiet(colors)}>{count}</Text>}
      </View>
      {count === 0 && <Text style={quiet(colors)}>{none}</Text>}
      {children}
    </Card>
  );
}

/** Everything that DayGoof knows about me, in one place. I can look at each part, and delete it. */
export default function KnowsScreen() {
  const { colors } = useLook();
  const { top, bottom } = useSafeAreaInsets();
  const [memory, setMemory] = useState<Memory | null>(null);
  const [problem, setProblem] = useState(false);
  const [photos, setPhotos] = useState(keptPhotos);
  const [fact, setFact] = useState('');
  const [open, setOpen] = useState<{ title: string; text?: string; photo?: string } | null>(null);

  const load = useCallback(() => {
    setPhotos(keptPhotos());
    return fetchMemory().then(m => { setMemory(m); setProblem(false); }).catch(() => setProblem(true));
  }, []);
  useFocusEffect(useCallback(() => { load(); }, [load]));

  const askFirst = (name: string, remove: () => unknown) => Alert.alert('Delete this?', name, [
    { text: 'Keep it', style: 'cancel' },
    { text: 'Delete', style: 'destructive', onPress: async () => { try { await remove(); await load(); } catch { toast('That didn’t work.'); } } },
  ]);
  async function look(id: string, name: string) {
    try { setOpen({ title: name, text: (await fetchText(id)).text }); } catch { toast('I can’t reach DayGoof.'); }
  }
  async function add() {
    if (!fact.trim()) return;
    try { await saveFact(fact.trim()); setFact(''); await load(); } catch (e) { toast(e instanceof Refused ? e.message : 'That didn’t work. You can save up to 20 facts.'); }
  }

  const row = (id: string, name: string, small?: string, onPress?: () => void) => (
    <View key={id} style={{ flexDirection: 'row', alignItems: 'center', gap: 8, borderTopWidth: 1, borderTopColor: colors.line }}>
      <Pressable disabled={!onPress} onPress={onPress} accessibilityRole={onPress ? 'button' : undefined} style={{ flex: 1, minHeight: 48, justifyContent: 'center', paddingVertical: 6 }}>
        <Text style={words(colors, 14)}>{name}</Text>
        {!!small && <Text numberOfLines={2} style={quiet(colors)}>{small}</Text>}
      </Pressable>
      <Pressable onPress={() => askFirst(name, () => forget(id))} accessibilityRole="button" accessibilityLabel={`Delete ${name}`} style={{ width: 46, height: 46, alignItems: 'center', justifyContent: 'center' }}>
        <Icon name="bin" size={20} color={colors.soft} />
      </Pressable>
    </View>
  );

  return (
    <Step step={0} of={1} title="What I know about you" note="Look at it, add something, or delete it. Deleted means I don’t use it anymore."
      onBack={() => (router.canGoBack() ? router.back() : router.replace('/settings'))} main={{ text: 'Add a photo', onPress: () => router.push('/photo') }}>
      {!memory && <Card><Text style={words(colors)}>{problem ? 'I can’t reach DayGoof.' : 'Loading…'}</Text>{problem && <BigButton text="Try again" onPress={load} />}</Card>}
      {memory && <>
        <Group title="My week" icon="calendar" count={memory.fixed_times.length} none="No classes or shifts yet. Take a photo of your timetable, and I read it.">
          {DAYS.map((day, n) => {
            const lessons = memory.fixed_times.filter(f => f.weekday === n);
            return lessons.length > 0 && (
              <View key={day} style={{ marginTop: 10 }}>
                <Text style={[quiet(colors), { fontFamily: font.strong }]}>{day}</Text>
                {lessons.map(f => row(f.id, f.title, `${f.start} to ${f.end}`))}
              </View>
            );
          })}
        </Group>
        <Group title="Facts for every day" icon="person" count={memory.facts.length} none="Such as: I can’t focus after lunch.">
          {memory.facts.map(f => row(f.id, f.fact))}
          <Field label="Add a fact" value={fact} onChangeText={setFact} maxLength={200} placeholder="I go to bed at 23:00" onSubmitEditing={add} returnKeyType="done" />
          {!!fact.trim() && <BigButton text="Save it" onPress={add} />}
        </Group>
        <Group title="Notes and texts" icon="book" count={memory.texts.length} none="What you tell me or photograph, such as a notice or a syllabus.">
          {memory.texts.map(t => row(t.id, t.title || (t.kind === 'note' ? 'Note' : 'Text'), t.begins, () => look(t.id, t.title || 'Note')))}
        </Group>
      </>}
      <Group title="Photos" icon="photo" count={photos.length} none="Photos that I read stay on this phone. Only their text goes to your account.">
        {photos.length > 0 && (
          <View style={{ flexDirection: 'row', flexWrap: 'wrap', gap: 10, marginTop: 8 }}>
            {photos.map(p => (
              <Pressable key={p.uri} onPress={() => setOpen({ title: when(new Date(p.at).toISOString()), photo: p.uri })} accessibilityRole="imagebutton" accessibilityLabel="Look at this photo">
                <Image source={{ uri: p.uri }} resizeMethod="resize" style={{ width: 92, height: 92, borderRadius: 12 }} />
              </Pressable>
            ))}
          </View>
        )}
      </Group>
      <Modal visible={!!open} transparent={false} animationType="fade" onRequestClose={() => setOpen(null)}>
        <View style={{ flex: 1, backgroundColor: '#101417', paddingTop: top + 12, paddingBottom: bottom + 12, paddingHorizontal: 16 }}>
          <Text style={{ fontFamily: font.strong, fontSize: 18, color: '#ffffff', marginBottom: 12 }}>{open?.title}</Text>
          {open?.photo ? <Image source={{ uri: open.photo }} resizeMode="contain" style={{ flex: 1 }} />
            : <ScrollView style={{ flex: 1 }}><Text selectable style={{ fontFamily: font.normal, fontSize: 15, lineHeight: 23, color: '#ffffff' }}>{open?.text}</Text></ScrollView>}
          <View style={{ flexDirection: 'row', gap: 12, marginTop: 12 }}>
            {[['Close', () => setOpen(null)], ...(open?.photo ? [['Delete', () => { const p = open.photo!; setOpen(null); askFirst('This photo', () => removePhoto(p)); }]] : [])].map(([text, press]) => (
              <Pressable key={text as string} onPress={press as () => void} accessibilityRole="button" style={{ flex: 1, minHeight: 50, borderRadius: 25, alignItems: 'center', justifyContent: 'center', borderWidth: 1, borderColor: 'rgba(255,255,255,0.4)' }}>
                <Text style={{ fontFamily: font.strong, fontSize: 15, color: '#ffffff' }}>{text as string}</Text>
              </Pressable>
            ))}
          </View>
        </View>
      </Modal>
    </Step>
  );
}
