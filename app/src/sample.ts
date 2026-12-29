import type { Block } from './database';
import { replaceAll, upcoming } from './database';
import { resetAlarms } from './alarms';
import { today } from './time';

const PLAN = [  // minutes from now: start and end
  [-150, -60, 'College assignment', 'college', null, 'done'],
  [-60, -30, 'GitHub project', 'github_project', null, 'skip'],
  [-30, 2, 'LeetCode', 'leetcode', 'Two medium graph problems', null],
  [2, 20, 'Break', 'break', 'Walk outside', null],
  [20, 110, 'Striver DSA', 'striver_dsa', 'Binary trees, 3 videos', null],
  [110, 200, 'Contest practice', 'contest', 'One virtual contest', null],
] as const;

/** Tasks that are only on this phone, to try the app without a server. */
export const isSample = (id: string) => id.startsWith('sample-');

export function sampleDay(now = new Date()): Block[] {
  const minute = now.getHours() * 60 + now.getMinutes();
  const clock = (m: number) => `${String(Math.floor(m / 60)).padStart(2, '0')}:${String(m % 60).padStart(2, '0')}`;
  return PLAN.flatMap(([from, to, title, category, notes, status], i) => {
    const start = Math.max(0, minute + from), end = Math.min(24 * 60 - 1, minute + to);
    return end <= start ? [] : [{
      id: `sample-${i}`, day: today(now), start: clock(start), end: clock(end), title, category, notes, status,
    }];
  });
}

export async function startSampleDay() {
  await replaceAll(sampleDay());
  await resetAlarms(await upcoming());
}
