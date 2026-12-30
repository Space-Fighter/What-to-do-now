import { launchCameraAsync, launchImageLibraryAsync, requestCameraPermissionsAsync } from 'expo-image-picker';
import { router } from 'expo-router';
import { useState } from 'react';
import { Image, Pressable, Text, TextInput, View } from 'react-native';
import { saveText, saveTimetable } from '../api';
import { readPhoto } from '../eyes';
import { Icon } from '../Icon';
import { keepPhoto } from '../kept';
import { font, useLook } from '../look';
import { BigButton, Card, Choices, Field, quiet, toast, words } from '../parts';
import { loadSettings } from '../settings';
import { Quiet, Step } from '../Steps';
import { plainText, readTimetable, type Lesson } from '../timetable';

const DAYS = ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun'];
const TIME = /^([01]\d|2[0-3]):[0-5]\d$/;
type Row = Lesson & { key: number };
let keys = 0;
const asRow = (l: Lesson): Row => ({ ...l, key: ++keys });
const wrong = (r: Row) => !r.title.trim() || !TIME.test(r.start) || !TIME.test(r.end) || r.end <= r.start;

/** A photo of a timetable, a shift plan or a notice. The phone reads it, I check it, then it is saved. */
export default function PhotoScreen() {
  const { colors } = useLook();
  const [photo, setPhoto] = useState('');
  const [rows, setRows] = useState<Row[]>([]);
  const [text, setText] = useState('');
  const [title, setTitle] = useState('');
  const [as, setAs] = useState<'week' | 'text'>('week');
  const [busy, setBusy] = useState(false);
  const back = () => (router.canGoBack() ? router.back() : router.replace('/talk'));

  async function pick(camera: boolean) {
    if (busy) return;
    if (!(await loadSettings()).url) return toast('Please sign in first. You find it in Settings.');
    if (camera && !(await requestCameraPermissionsAsync()).granted) return toast('Please allow the camera in the phone’s settings.');
    const picked = await (camera ? launchCameraAsync : launchImageLibraryAsync)({ mediaTypes: ['images'], quality: 0.9 });
    if (picked.canceled) return;
    setBusy(true);
    try {
      const uri = picked.assets[0].uri;
      const seen = await readPhoto(uri);
      if (!seen.length) toast('I see no words in this photo. Try again with more light, and hold the phone straight.');
      else {
        const lessons = readTimetable(seen);
        setRows(lessons.map(asRow));
        setText(plainText(seen));
        setAs(lessons.length ? 'week' : 'text');
        setPhoto(uri);
      }
    } catch {
      toast('This photo can’t be read. Try another one.');
    }
    setBusy(false);
  }

  async function save() {
    if (busy) return;
    if (as === 'week' && rows.some(wrong)) return toast('Please check the red lines. A time looks like 09:00.');
    setBusy(true);
    try {
      if (as === 'week') await saveTimetable(rows.map(({ key, ...l }) => ({ ...l, title: l.title.trim() })));
      else await saveText(title.trim(), text.trim());
      try { keepPhoto(photo); } catch { /* the text is saved, and that is what counts */ }
      toast(as === 'week' ? 'Saved. I keep these times free every week.' : 'Saved. I remember this text.');
      router.replace('/knows');
    } catch {
      toast('I can’t reach DayGoof. Nothing is lost, try again.');
    }
    setBusy(false);
  }

  if (!photo) return (
    <Step step={0} of={1} title="Show me your timetable" note="From school, college or work. A notice or a syllabus works too." onBack={back}
      main={{ text: busy ? 'Reading it…' : 'Take a photo', onPress: () => pick(true) }} other={{ text: 'Choose one from my photos', onPress: () => pick(false) }}>
      <Card>
        {['Hold the phone straight, so that the lines are level.', 'All days and times should be in the photo.', 'Your phone reads it by itself. The photo is not sent anywhere.'].map(t => (
          <View key={t} style={{ flexDirection: 'row', alignItems: 'center', gap: 12, minHeight: 44 }}>
            <Icon name="check" color={colors.text} size={18} /><Text style={[words(colors), { flex: 1 }]}>{t}</Text>
          </View>
        ))}
      </Card>
    </Step>
  );

  const change = (key: number, part: Partial<Lesson>) => setRows(all => all.map(r => (r.key === key ? { ...r, ...part } : r)));
  const box = { minHeight: 46, paddingHorizontal: 10, paddingVertical: 8, borderWidth: 1, borderRadius: 10, backgroundColor: colors.row, fontFamily: font.normal, fontSize: 15, color: colors.text } as const;
  const ready = as === 'week' ? rows.length > 0 : !!text.trim();
  return (
    <Step step={0} of={1} title="Is this right?" note="I can misread a word. Correct it here, then save it." onBack={() => setPhoto('')}
      main={ready ? { text: busy ? 'One moment…' : 'Save it', onPress: save } : undefined}>
      <Card>
        <Image source={{ uri: photo }} resizeMode="contain" resizeMethod="resize" style={{ width: '100%', height: 200 }} />
        <Choices all={['week', 'text'] as const} now={as} name={a => (a === 'week' ? 'Every week' : 'Only a text')} onChoose={setAs} />
      </Card>
      {as === 'text' ? (
        <Card>
          <Field label="Name" value={title} onChangeText={setTitle} maxLength={120} placeholder="Exam notice" />
          <TextInput value={text} onChangeText={setText} multiline maxLength={50_000} accessibilityLabel="What I read" style={[box, { marginTop: 12, borderColor: colors.line, minHeight: 180, textAlignVertical: 'top' }]} />
        </Card>
      ) : <>
        {rows.length === 0 && <Card><Text style={words(colors)}>I found no days and times in it. Add them here, or save it as a text.</Text></Card>}
        {rows.map(r => {
          const red = wrong(r);
          const time = (side: 'start' | 'end') => (
            <TextInput value={r[side]} onChangeText={t => change(r.key, { [side]: t })} maxLength={5} accessibilityLabel={side === 'start' ? 'From' : 'Until'} keyboardType="numbers-and-punctuation"
              style={[box, { width: 72, textAlign: 'center', borderColor: red ? '#ef4444' : colors.line }]} />
          );
          return (
            <Card key={r.key}>
              <TextInput value={r.title} onChangeText={t => change(r.key, { title: t })} maxLength={120} accessibilityLabel="Subject" style={[box, { borderColor: red ? '#ef4444' : colors.line }]} />
              <View style={{ flexDirection: 'row', alignItems: 'center', gap: 8, marginTop: 8 }}>
                <Pressable onPress={() => change(r.key, { weekday: r.weekday % 7 + 1 })} accessibilityRole="button" accessibilityLabel={`${DAYS[r.weekday - 1]}. Tap for the next day`}
                  style={{ minWidth: 58, minHeight: 46, borderRadius: 10, borderWidth: 1, borderColor: colors.line, alignItems: 'center', justifyContent: 'center' }}>
                  <Text style={[words(colors), { fontFamily: font.strong }]}>{DAYS[r.weekday - 1]}</Text>
                </Pressable>
                {time('start')}<Text style={quiet(colors)}>to</Text>{time('end')}
                <View style={{ flex: 1 }} />
                <Pressable onPress={() => setRows(all => all.filter(o => o.key !== r.key))} accessibilityRole="button" accessibilityLabel={`Leave out ${r.title}`} style={{ width: 44, height: 46, alignItems: 'center', justifyContent: 'center' }}>
                  <Icon name="bin" size={20} color={colors.soft} />
                </Pressable>
              </View>
            </Card>
          );
        })}
        <Quiet text="Add a line" onPress={() => setRows([...rows, asRow({ title: '', weekday: rows.at(-1)?.weekday ?? 1, start: '09:00', end: '10:00' })])} />
      </>}
    </Step>
  );
}
