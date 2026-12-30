import { afterEach, expect, test, vi } from 'vitest';
import { lastWeek, streak } from '../src/streak';
import { clock, countdown, today } from '../src/time';

const setAll = vi.fn();
vi.mock('expo-crypto', () => ({ CryptoDigestAlgorithm: {}, digestStringAsync: async () => 'x' }));
vi.mock('expo', () => ({ requireNativeModule: () => ({ setAll }) }));
vi.mock('../src/engine', () => ({ Native: null, numberOf: () => 0, speaksNaturally: async () => false }));
vi.mock('../src/settings', () => ({ loadSettings: async () => ({ voice: null, rate: 1, sound: 'bell' }) }));
vi.mock('../src/database', () => ({}));
vi.mock('expo-speech', () => ({ speak: vi.fn(), stop: vi.fn() }));

afterEach(() => { vi.useRealTimers(); setAll.mockClear(); });

const day = (day: string, percent_done: number) => ({ day, total: 10, done: percent_done / 10, percent_done });
const block = (start: string, notes: string | null = null) => ({
  id: start, day: '2030-01-15', start, end: '23:00', title: 'LeetCode',
  category: 'leetcode', notes, status: null,
});

test('times always have two digits', () => {
  const d = new Date(2030, 0, 5, 9, 7);
  expect([today(d), clock(d)]).toEqual(['2030-01-05', '09:07']);
});

test('a streak stops at the first bad day', () => {
  expect(streak([day('2030-01-14', 80), day('2030-01-13', 70), day('2030-01-12', 60), day('2030-01-11', 90)], '2030-01-15')).toBe(2);
});

test('today cannot break a streak, but it can add to it', () => {
  const before = [day('2030-01-14', 100)];
  expect(streak([day('2030-01-15', 10), ...before], '2030-01-15')).toBe(1);
  expect(streak([day('2030-01-15', 70), ...before], '2030-01-15')).toBe(2);
  expect(streak([], '2030-01-15')).toBe(0);
});

test('only tasks that are still ahead get an alarm', async () => {
  vi.useFakeTimers({ now: new Date(2030, 0, 15, 12, 0) });
  const { resetAlarms } = await import('../src/alarms');
  await resetAlarms([block('11:59'), block('12:00'), block('12:01', 'Two graph problems.')]);
  expect(setAll).toHaveBeenCalledWith([{
    id: '12:01', day: '2030-01-15', time: '12:01', title: 'LeetCode', voice: null, rate: 1, sound: 'bell', spoken: null,
    sentence: "It's 12:01. LeetCode. Until 23:00. Two graph problems.",
  }]);
});

test('the week always has seven days, and an empty day has no plan', () => {
  const week = lastWeek([day('2030-01-14', 80)], '2030-01-15');
  expect(week.map(d => d.percent_done)).toEqual([0, 0, 0, 0, 0, 80, 0]);
  expect([week[0].day, week[6].day]).toEqual(['2030-01-09', '2030-01-15']);
});

test('the countdown shows hours only when it needs them', () => {
  const now = new Date(2030, 0, 15, 9, 0, 55);
  expect([countdown(now, '09:25'), countdown(now, '10:25'), countdown(now, '08:00')]).toEqual(['24:05', '1:24:05', '00:00']);
});

test('the sample day rings two minutes from now, and never passes midnight', async () => {
  const { sampleDay } = await import('../src/sample');
  const next = sampleDay(new Date(2030, 0, 15, 9, 30)).find(b => b.start > '09:30');
  expect(next).toMatchObject({ start: '09:32', title: 'Break' });
  for (const b of sampleDay(new Date(2030, 0, 15, 23, 40))) expect(b.start < b.end).toBe(true);
});

test('a server address is cleaned up, and must be safe', async () => {
  const { cleanAddress } = await import('../src/address');
  expect(cleanAddress(' DayGoof.onrender.com/connect#x ')).toBe('https://daygoof.onrender.com');
  expect(cleanAddress('https://my-pc.tail1234.ts.net/')).toBe('https://my-pc.tail1234.ts.net');
  expect(cleanAddress('https://daygoof.com:8443')).toBe('https://daygoof.com:8443');
  for (const bad of ['http://daygoof.com', 'daygoof', '', 'javascript:alert(1)', 'https://a@evil.com', 'https://a b.com']) expect(cleanAddress(bad)).toBeNull();
});
