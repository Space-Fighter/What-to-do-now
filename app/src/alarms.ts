import { requireNativeModule } from 'expo';
import type { Block } from './database';
import { loadSettings } from './settings';
import { clock, today } from './time';

/** For the button in Settings. It isn't part of the plan, so it is never sent to the server. */
export const testBlock = (): Block => ({
  id: '00000000-0000-4000-8000-000000000000', day: today(), start: clock(), end: clock(),
  title: 'This is a test alarm', category: 'other', notes: null, status: null,
});

let rang = false;
/** The test alarm was answered, so the welcome doesn't need to ask whether it rang. */
export const testWasAnswered = () => { rang = true; };
export const takeTestAnswer = () => { const it = rang; rang = false; return it; };

type Alarm = {
  id: string; day: string; time: string; title: string;
  sentence: string; voice: string | null; rate: number; sound: string;
};

// Written in Kotlin and Swift: see modules/daygoof-alarm.
const Native = requireNativeModule<{
  setAll(alarms: Alarm[]): Promise<void>;
  snooze(alarm: Alarm, minutes: number): Promise<void>;
  stopRinging(id: string): Promise<void>;
  takeOpened(): Promise<string | null>;
  problems(): Promise<string[]>;
  fix(problem: string): Promise<void>;
  playSound(sound: string): Promise<number>;
  stopSound(): Promise<void>;
  leaveIfLocked(): Promise<void>;
}>('DayGoofAlarm');

export const { stopRinging, takeOpened, problems, fix } = Native;

/** Plays a sound once, for the list in Settings. Answers how long it takes, in milliseconds. */
export const { playSound, stopSound } = Native;

/** After an answer on the lock screen, the phone shows its lock screen again. */
export const { leaveIfLocked } = Native;

export const SOUNDS = [
  { id: 'phone', name: 'My phone’s alarm sound' },
  { id: 'tick', name: 'Tick tock clock' },
  { id: 'bell', name: 'Bell tick tock' },
  { id: 'gong', name: 'Long clock gong' },
  { id: 'old', name: 'Old big clock' },
];

export const isAhead = (b: Block) =>
  `${b.day} ${b.start}` > `${today()} ${clock()}`;

export function sentenceFor(b: Block): string {
  const words = `It's ${b.start}. ${b.title}. Until ${b.end}.`;
  return b.notes ? `${words} ${b.notes}` : words;
}

async function toAlarm(b: Block): Promise<Alarm> {
  const { voice, rate, sound } = await loadSettings();
  return {
    id: b.id, day: b.day, time: b.start, title: b.title,
    sentence: sentenceFor(b), voice, rate, sound,
  };
}

export async function resetAlarms(blocks: Block[]) {
  const ahead = blocks.filter(isAhead);
  await Native.setAll(await Promise.all(ahead.map(toAlarm)));
}

export async function snooze(b: Block, minutes: number) {
  await Native.snooze(await toAlarm(b), minutes);
}
