import { afterEach, expect, test, vi } from 'vitest';
import { streak } from '../src/streak';
import { clock, today } from '../src/time';

const setAll = vi.fn();
vi.mock('expo', () => ({ requireNativeModule: () => ({ setAll }) }));
vi.mock('../src/settings', () => ({ loadSettings: async () => ({ voice: null, rate: 1 }) }));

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
    id: '12:01', day: '2030-01-15', time: '12:01', title: 'LeetCode', voice: null, rate: 1,
    sentence: "It's 12:01. LeetCode. Until 23:00. Two graph problems.",
  }]);
});
