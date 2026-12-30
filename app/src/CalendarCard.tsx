import { useEffect, useState } from 'react';
import { Text } from 'react-native';
import { askForCalendar, myCalendars, stopReading, stopWriting } from './calendar';
import { useLook } from './look';
import { Caption, Choices, Fold, quiet, toast, Toggle, words } from './parts';
import { saveSettings, useSettings } from './settings';
import { sync } from './sync';

/** Google Calendar, or any other calendar on this phone. */
export function CalendarCard() {
  const { url, calendarRead, calendarInto } = useSettings();
  const note = !url ? 'Sign in first' : calendarRead && calendarInto ? 'Connected, both ways'
    : calendarRead ? 'I plan around your events' : calendarInto ? 'I copy your plan into it' : 'Not connected';
  return <Fold title="Google Calendar" icon="calendar" note={note}><Inside signedIn={!!url} /></Fold>;
}

function Inside({ signedIn }: { signedIn: boolean }) {
  const { colors } = useLook();
  const { calendarRead, calendarInto } = useSettings();
  const [busy, setBusy] = useState(false);
  const [all, setAll] = useState<Awaited<ReturnType<typeof myCalendars>>>([]);
  useEffect(() => { if (calendarInto) myCalendars().then(setAll).catch(() => {}); }, [!!calendarInto]);
  if (!signedIn) return <Text style={quiet(colors)}>Then I plan around your events, and write your plan into your calendar.</Text>;

  async function run(work: () => Promise<unknown>) {
    if (busy) return;
    setBusy(true);
    try {
      if (!(await askForCalendar())) toast('Please allow the calendar in the phone’s settings.');
      else { await work(); await sync().catch(() => toast('I can’t reach DayGoof. I try again later.')); }
    } catch {
      toast('That didn’t work. Please try again.');
    }
    setBusy(false);
  }
  async function write(on: boolean) {
    if (!on) return stopWriting();
    const found = await myCalendars();
    setAll(found);
    if (!found.length) return toast('This phone has no calendar to write into. Add your Google account to the phone first.');
    await saveSettings({ calendarInto: found[0].id });
  }
  const now = all.find(c => c.id === calendarInto);
  return <>
    <Toggle text="Plan around my events" on={calendarRead} onChange={on => run(() => (on ? saveSettings({ calendarRead: true }) : stopReading()))} />
    <Toggle text="Write my plan into my calendar" on={!!calendarInto} onChange={on => run(() => write(on))} />
    {!!calendarInto && all.length > 1 && <>
      <Caption>Into which calendar?</Caption>
      {all.map(c => <Choices key={c.id} all={[c.id]} now={calendarInto} name={() => (c.account && c.account !== c.title ? `${c.title}, ${c.account}` : c.title)}
        onChoose={id => { if (id !== calendarInto) run(async () => { await stopWriting(); await saveSettings({ calendarInto: id }); }); }} />)}
    </>}
    {now && !now.google && <Text style={[words(colors, 13), { marginTop: 8 }]}>This calendar isn’t from Google, so it stays on this phone.</Text>}
    <Text style={[quiet(colors), { marginTop: 8 }]}>This works through the calendar on your phone, which Google keeps up to date. If you connect it, the titles and times of your next four weeks go to your DayGoof account.</Text>
  </>;
}
