import { CryptoDigestAlgorithm, digestStringAsync } from 'expo-crypto';
import { requireNativeModule } from 'expo';
import type { Block } from './database';
import { Native as Voice, numberOf, speaksNaturally } from './engine';
import { loadSettings } from './settings';
import { clock, today } from './time';
import { spokenForm } from './turns';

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
  spoken: string | null;  // a sound file with the sentence in the natural voice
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

/** The same words in the same voice always have the same file. */
const fileFor = async (sentence: string, voice: string | null, rate: number) =>
  `${(await digestStringAsync(CryptoDigestAlgorithm.SHA256, `${numberOf(voice)} ${rate} ${spokenForm(sentence)}`)).slice(0, 24)}.wav`;

const SOON = 12;
let speaking: Promise<unknown> = Promise.resolve();

/** Speaks the next sentences into files now. When an alarm rings, there is no time for that. Without a file, the phone's voice speaks. */
function prepare(alarms: Alarm[], all = false) {
  speaking = speaking.then(async () => {
    for (const a of alarms.filter(a => a.spoken).slice(0, SOON)) await Voice!.record(a.spoken!, spokenForm(a.sentence), numberOf(a.voice), a.rate);
    if (all) await Voice?.keepRecords(alarms.flatMap(a => a.spoken ?? []));
  }).catch(() => {});
}

async function toAlarm(b: Block): Promise<Alarm> {
  const { voice, rate, sound } = await loadSettings();
  const sentence = sentenceFor(b);
  return {
    id: b.id, day: b.day, time: b.start, title: b.title,
    sentence, voice, rate, sound,
    spoken: (await speaksNaturally(voice)) ? await fileFor(sentence, voice, rate) : null,
  };
}

export async function resetAlarms(blocks: Block[]) {
  const ahead = blocks.filter(isAhead).sort((a, b) => `${a.day}${a.start}`.localeCompare(`${b.day}${b.start}`));
  const alarms = await Promise.all(ahead.map(toAlarm));
  await Native.setAll(alarms);  // first, so nothing can stop the ring
  prepare(alarms, true);
}

export async function snooze(b: Block, minutes: number) {
  const alarm = await toAlarm(b);
  await Native.snooze(alarm, minutes);
  prepare([alarm]);
}
