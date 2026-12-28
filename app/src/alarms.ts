import { requireNativeModule } from 'expo';
import type { Block } from './database';
import { loadSettings } from './settings';
import { clock, today } from './time';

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
