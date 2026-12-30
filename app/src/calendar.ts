// My calendar. The phone already keeps it in step with Google, so DayGoof talks to the phone and needs no
// Google key. My events keep their time free, and my plan is copied into the calendar that I choose.
import { Availability, EntityTypes, EventStatus, ExpoCalendar, ExpoCalendarEvent, getCalendarPermissions, getCalendars, listEvents, requestCalendarPermissions } from 'expo-calendar';
import { forgetCalendar, sendCalendar, type CalendarEvent, type Wish } from './api';
import { blocksFrom, links, removeLink, saveLink, type Block } from './database';
import { isSample } from './sample';
import { loadSettings, saveSettings } from './settings';
import { clock, today } from './time';

const MINE = 'From DayGoof';  // stands in the notes of each event that DayGoof made
const DAYS_AHEAD = 28;

export const askForCalendar = async () => (await requestCalendarPermissions()).granted;

/** The calendars I may write into, Google's first. */
export async function myCalendars() {
  const all = (await getCalendars(EntityTypes.EVENT)).filter(c => c.allowsModifications);
  const isGoogle = (c: ExpoCalendar) => c.source?.type === 'com.google' || /gmail|google/i.test(`${c.ownerAccount} ${c.source?.name}`);
  return all.map(c => ({ id: c.id, title: c.title, account: c.source?.name ?? '', google: isGoogle(c), first: !!c.isPrimary }))
    .sort((a, b) => Number(b.google) - Number(a.google) || Number(b.first) - Number(a.first));
}

export async function stopReading() {
  await saveSettings({ calendarRead: false });
  await forgetCalendar();
}

const at = (day: string, time: string) => new Date(`${day}T${time}:00`);

/** An event as the plan understands it: one day, from … to …. null: it takes no time of mine. */
export function asBusy(e: ExpoCalendarEvent, canWrite: boolean): CalendarEvent | null {
  if (e.allDay || e.availability === Availability.FREE || e.status === EventStatus.CANCELED || e.notes?.includes(MINE)) return null;
  const start = new Date(e.startDate), end = new Date(e.endDate);
  const day = today(start), repeats = !!e.recurrenceRule || !!e.originalId;
  const until = today(end) === day ? clock(end) : '23:59';  // past midnight: only the part of the first day
  if (until <= clock(start)) return null;
  return { phone_id: repeats ? `${e.id}@${start.toISOString()}` : e.id, title: e.title?.slice(0, 300) || 'Busy', day, start: clock(start), end: until, can_change: canWrite && !repeats };
}

async function read(): Promise<CalendarEvent[]> {
  const calendars = (await getCalendars(EntityTypes.EVENT)).filter(c => c.isVisible !== false);
  if (!calendars.length) return [];
  const writable = new Set(calendars.filter(c => c.allowsModifications).map(c => c.id));
  const from = at(today(), '00:00'), to = new Date(from.getTime() + DAYS_AHEAD * 86_400_000);
  const found = await listEvents(calendars, from, to);
  return found.map(e => asBusy(e, writable.has(e.calendarId))).filter(e => e !== null).filter(e => e.day >= today()).slice(0, 1000);
}

/** The assistant changed an event. Now it changes in the calendar too. */
async function fulfil(w: Wish) {
  const event = await ExpoCalendarEvent.get(w.phone_id);
  if (w.wish === 'delete') await event.delete();
  else await event.update({ startDate: at(w.day, w.start), endDate: at(w.day, w.end) });
}

const looks = (b: Block) => [b.day, b.start, b.end, b.title].join('|');

/** Makes the calendar say the same as my plan. Past days stay as they were. */
async function copyPlan(into: string) {
  const plan = (await blocksFrom(today())).filter(b => b.status !== 'skip' && !isSample(b.id));
  const old = new Map((await links()).map(l => [l.block_id, l]));
  const calendar = await ExpoCalendar.get(into);
  // A new phone, or a new installation, doesn't know the events that it made before. It finds them by their note.
  const known = new Set([...old.values()].map(l => l.event_id));
  let lost: ExpoCalendarEvent[] | null = null;
  const findLost = async () => lost ??= (await calendar.listEvents(at(today(), '00:00'), new Date(Date.now() + DAYS_AHEAD * 86_400_000)))
    .filter(e => e.notes?.includes(MINE) && !known.has(e.id));

  for (const b of plan) {
    const link = old.get(b.id);
    old.delete(b.id);
    if (link?.looks === looks(b)) continue;
    const details = { title: b.title, startDate: at(b.day, b.start), endDate: at(b.day, b.end), notes: MINE, alarms: [] };  // DayGoof rings itself
    let id = '';
    if (link) id = await ExpoCalendarEvent.get(link.event_id).then(async e => { await e.update(details); return e.id; }).catch(() => '');
    if (!id) {
      const same = (await findLost()).find(e => e.title === b.title && +new Date(e.startDate) === +details.startDate);
      if (same) { await same.update(details); id = same.id; } else id = (await calendar.createEvent(details)).id;
    }
    await saveLink({ block_id: b.id, event_id: id, day: b.day, looks: looks(b) });
  }
  for (const l of old.values()) {  // these tasks aren't in the plan anymore
    if (l.day >= today()) await ExpoCalendarEvent.get(l.event_id).then(e => e.delete()).catch(() => {});
    await removeLink(l.block_id);
  }
}

/** Takes DayGoof's future events out of the calendar again. */
export async function stopWriting() {
  await saveSettings({ calendarInto: '' });
  for (const l of await links()) {
    if (l.day >= today()) await ExpoCalendarEvent.get(l.event_id).then(e => e.delete()).catch(() => {});
    await removeLink(l.block_id);
  }
}

/** A part of each sync. */
export async function syncCalendar() {
  const { calendarRead, calendarInto } = await loadSettings();
  if (!calendarRead && !calendarInto) return;
  if (!(await getCalendarPermissions()).granted) return;
  if (calendarRead) {
    const wishes = await sendCalendar(await read(), []);
    if (wishes.length) {
      // Also if one fails, because the event is gone: then the new copy tells the server the truth.
      for (const w of wishes) await fulfil(w).catch(() => {});
      await sendCalendar(await read(), wishes.map(w => w.id));
    }
  }
  if (calendarInto) await copyPlan(calendarInto);
}
