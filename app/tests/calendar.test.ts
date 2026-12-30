import { beforeEach, expect, test, vi } from 'vitest';

// A pretend calendar on the phone and a pretend server.
type E = { id: string; calendarId: string; title: string; startDate: Date; endDate: Date; notes?: string; allDay?: boolean; recurrenceRule?: object; availability?: string };
let events: E[] = [], links: { block_id: string; event_id: string; day: string; looks: string }[] = [], blocks: object[] = [];
let settings = { calendarRead: true, calendarInto: '' };
const sent: { events: { title: string }[]; done: string[] }[] = [];
let wishes: object[] = [], next = 0;
const alive = (e: E) => ({ ...e, update: async (d: object) => { Object.assign(e, d); }, delete: async () => { events = events.filter(x => x !== e); } });
const find = async (id: string) => { const e = events.find(x => x.id === id); if (!e) throw new Error('gone'); return alive(e); };
const home = { id: 'c', title: 'Me', allowsModifications: true, source: { name: 'me', type: 'com.google' },
  listEvents: async () => events.map(alive), createEvent: async (d: E) => { const e = { ...d, id: `new${++next}`, calendarId: 'c' }; events.push(e); return e; } };

vi.mock('expo-calendar', () => ({
  Availability: { FREE: 'free' }, EventStatus: { CANCELED: 'canceled' }, EntityTypes: { EVENT: 'event' },
  getCalendars: async () => [home], listEvents: async () => events.map(alive), getCalendarPermissions: async () => ({ granted: true }),
  requestCalendarPermissions: async () => ({ granted: true }), ExpoCalendar: { get: async () => home }, ExpoCalendarEvent: { get: find },
}));
vi.mock('../src/settings', () => ({ loadSettings: async () => settings, saveSettings: async (s: object) => { Object.assign(settings, s); } }));
vi.mock('../src/sample', () => ({ isSample: () => false }));
vi.mock('../src/api', () => ({ forgetCalendar: async () => {}, sendCalendar: async (all: { title: string }[], done: string[]) => { sent.push({ events: all, done }); const w = wishes; wishes = []; return w; } }));
vi.mock('../src/database', () => ({
  blocksFrom: async () => blocks, links: async () => [...links],
  saveLink: async (l: (typeof links)[0]) => { links = [...links.filter(x => x.block_id !== l.block_id), l]; },
  removeLink: async (id: string) => { links = links.filter(l => l.block_id !== id); },
}));
const { syncCalendar, stopWriting } = await import('../src/calendar');
const { today } = await import('../src/time');

const day = today();
const event = (id: string, title: string, from: string, to: string, more = {}): E => ({ id, calendarId: 'c', title, startDate: new Date(`${day}T${from}:00`), endDate: new Date(`${day}T${to}:00`), ...more });
const task = (id: string, title: string, start: string, end: string) => ({ id, title, start, end, day, status: null });
beforeEach(() => { events = []; links = []; blocks = []; sent.length = 0; wishes = []; settings = { calendarRead: true, calendarInto: '' }; });

test('only events that take my time are sent', async () => {
  events = [event('1', 'Dentist', '15:00', '16:00'), event('2', 'Birthday', '00:00', '23:00', { allDay: true }), event('3', 'Maybe', '10:00', '11:00', { availability: 'free' }),
    event('4', 'Gym', '17:00', '18:00', { notes: 'From DayGoof' }), event('5', 'Stand-up', '09:00', '09:15', { recurrenceRule: {} })];
  await syncCalendar();
  expect(sent[0].events).toMatchObject([{ phone_id: '1', title: 'Dentist', start: '15:00', end: '16:00', can_change: true }, { title: 'Stand-up', can_change: false }]);
});

test('what the assistant changed happens in the calendar, also if one event is gone', async () => {
  events = [event('1', 'Dentist', '15:00', '16:00'), event('2', 'Call', '10:00', '11:00')];
  wishes = [{ id: 'a', phone_id: '1', wish: 'move', day, start: '17:00', end: '18:00' }, { id: 'b', phone_id: '2', wish: 'delete', day, start: '10:00', end: '11:00' }, { id: 'c', phone_id: '9', wish: 'delete', day, start: '10:00', end: '11:00' }];
  await syncCalendar();
  expect(sent[1]).toMatchObject({ done: ['a', 'b', 'c'], events: [{ title: 'Dentist', start: '17:00', end: '18:00' }] });
});

test('the plan is copied once, follows changes, and never touches my own events', async () => {
  settings = { calendarRead: false, calendarInto: 'c' };
  events = [event('1', 'Dentist', '15:00', '16:00')];
  blocks = [task('t1', 'LeetCode', '09:00', '10:00'), task('t2', 'Gym', '17:00', '18:00')];
  await syncCalendar(); await syncCalendar();
  expect(events.map(e => e.title)).toEqual(['Dentist', 'LeetCode', 'Gym']);
  blocks = [task('t1', 'LeetCode', '11:00', '12:00')];
  await syncCalendar();
  expect(events.map(e => [e.title, e.startDate.getHours()])).toEqual([['Dentist', 15], ['LeetCode', 11]]);
  links = [];  // the app was installed again
  await syncCalendar();
  expect(events).toHaveLength(2);
  await stopWriting();
  expect(events.map(e => e.title)).toEqual(['Dentist']);
});
