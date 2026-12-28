import { requireNativeModule } from 'expo';
import type { Block } from './database';
import { loadSettings } from './settings';
import { clock, today } from './time';

/** For the button in Settings. It isn't part of the plan, so it is never sent to the server. */
export const testBlock = (): Block => ({
  id: '00000000-0000-4000-8000-000000000000', day: today(), start: clock(), end: clock(),
  title: 'This is a test alarm', category: 'other', notes: null, status: null,
});

type Alarm = {
  id: string; day: string; time: string; title: string;
  sentence: string; voice: string | null; rate: number;
};

// Written in Kotlin and Swift: see modules/daypilot-alarm.
const Native = requireNativeModule<{
  setAll(alarms: Alarm[]): Promise<void>;
  snooze(alarm: Alarm, minutes: number): Promise<void>;
  stopRinging(id: string): Promise<void>;
  takeOpened(): Promise<string | null>;
  problems(): Promise<string[]>;
  fix(problem: string): Promise<void>;
}>('DayPilotAlarm');

export const { stopRinging, takeOpened, problems, fix } = Native;

export const isAhead = (b: Block) =>
  `${b.day} ${b.start}` > `${today()} ${clock()}`;

export function sentenceFor(b: Block): string {
  const words = `It's ${b.start}. ${b.title}. Until ${b.end}.`;
  return b.notes ? `${words} ${b.notes}` : words;
}

async function toAlarm(b: Block): Promise<Alarm> {
  const { voice, rate } = await loadSettings();
  return {
    id: b.id, day: b.day, time: b.start, title: b.title,
    sentence: sentenceFor(b), voice, rate,
  };
}

export async function resetAlarms(blocks: Block[]) {
  const ahead = blocks.filter(isAhead);
  await Native.setAll(await Promise.all(ahead.map(toAlarm)));
}

export async function snooze(b: Block, minutes: number) {
  await Native.snooze(await toAlarm(b), minutes);
}
