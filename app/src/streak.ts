import type { Day } from './database';

/** Days in a row with at least 70% done, newest first. Today counts once it is good enough. */
export function streak(days: Day[], today: string): number {
  const finished = days.filter(d => d.day < today || d.percent_done >= 70);
  const firstMiss = finished.findIndex(d => d.percent_done < 70);
  return firstMiss === -1 ? finished.length : firstMiss;
}
