import type { Day } from './database';

/** Days in a row with at least 70% done, newest first. Today counts once it is good enough. */
export function streak(days: Day[], today: string): number {
  const finished = days.filter(d => d.day < today || d.percent_done >= 70);
  const firstMiss = finished.findIndex(d => d.percent_done < 70);
  return firstMiss === -1 ? finished.length : firstMiss;
}

/** The last seven days, oldest first. A day without a plan is empty. */
export function lastWeek(days: Day[], today: string): Day[] {
  return Array.from({ length: 7 }, (_, i) => {
    const date = new Date(`${today}T12:00:00Z`);
    date.setUTCDate(date.getUTCDate() - 6 + i);
    const day = date.toISOString().slice(0, 10);
    return days.find(d => d.day === day) ?? { day, total: 0, done: 0, percent_done: 0 };
  });
}
