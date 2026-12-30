// The natural voice and the good ears. Both are models that run on the phone, so talking is free and without limits.
// Written in Kotlin: see modules/daygoof-voice. On iPhone the phone's own voice and ears do the work for now.
import { requireOptionalNativeModule } from 'expo';
import { useSyncExternalStore } from 'react';
import { PermissionsAndroid } from 'react-native';
import { loadSettings, saveSettings } from './settings';

type Check = { seconds: number; speakMs: number; hearMs: number; heard: string };
type Events = {
  said: (e: { id: string }) => void;
  ears: (e: { event: string; text: string }) => void;
  fetched: (e: { bytes: number; step: string; why?: string }) => void;
  brain: (e: { bytes: number; step: string; why?: string }) => void;
};
export const Native = requireOptionalNativeModule<{
  ready(): boolean;
  size(): number;
  fetch(): void;
  stopFetch(): void;
  remove(): Promise<void>;
  warm(): Promise<void>;
  listen(names: string): Promise<void>;
  smaller(): Promise<boolean>;
  stopListening(): Promise<void>;
  speak(id: string, text: string, voice: number, speed: number): void;
  hush(): void;
  duck(on: boolean): void;
  record(name: string, text: string, voice: number, speed: number): Promise<string>;
  keepRecords(names: string[]): Promise<void>;
  check(): Promise<Check>;
  memory(): number;
  brainPath(name: string): string | null;
  fetchBrain(address: string, name: string, bytes: number, sha256: string): void;
  removeBrain(): Promise<void>;
  addListener<E extends keyof Events>(event: E, tell: Events[E]): { remove(): void };
}>('DayGoofVoice');

/** The six voices, in the order of the recording. The number behind is the voice inside the model. */
export const NATURAL = [
  { id: 'natural:0', name: 'Voice 1, a woman' }, { id: 'natural:5', name: 'Voice 2, a man' },
  { id: 'natural:1', name: 'Voice 3, a woman' }, { id: 'natural:6', name: 'Voice 4, a man' },
  { id: 'natural:2', name: 'Voice 5, a woman' }, { id: 'natural:7', name: 'Voice 6, a man' },
];
export const isNatural = (voice: string | null) => voice === null || voice.startsWith('natural:');
export const numberOf = (voice: string | null) => Number(voice?.split(':')[1] ?? 0);

/** May this voice speak with the model? No means: the phone's own voice speaks. */
export async function speaksNaturally(voice: string | null) {
  const { fast } = await loadSettings();
  return !!fast?.speak && isNatural(voice) && !!Native?.ready();
}
export const hearsWell = async () => !!(await loadSettings()).fast?.hear && !!Native?.ready();

/** Loads the models before the first word. They leave the memory again after two quiet minutes. */
export const warmUp = () => { hearsWell().then(yes => { if (yes) return Native!.warm(); }).catch(() => {}); };

export async function mayListen(askMe: boolean) {
  const mic = 'android.permission.RECORD_AUDIO';
  return askMe ? (await PermissionsAndroid.request(mic)) === 'granted' : PermissionsAndroid.check(mic);
}

// ---- the download

export type Download = { step: 'none' | 'download' | 'unpack' | 'check' | 'ready' | 'failed'; part: number; why?: string };
let now: Download = { step: Native?.ready() ? 'ready' : 'none', part: 0 };
const listeners = new Set<() => void>();
function set(next: Download) { now = next; listeners.forEach(tell => tell()); }

/** Fast enough means: it speaks quicker than the sound is long, and understands soon after I end. */
export const judge = (c: Check) => ({
  speak: c.speakMs < c.seconds * 900,
  hear: c.hearMs < 3_000 && /four|4/i.test(c.heard),
});

/** Every phone is different, so it is measured once after the download. */
async function check() {
  set({ step: 'check', part: 1 });
  try {
    await Native!.warm();
    const fast = judge(await Native!.check());
    // Too slow, or it misunderstood: try the small ears before the phone's own ones.
    if (!fast.hear && await Native!.smaller()) return load();
    // An old voice that I chose before must not hide the new ones, which I have just asked for.
    const { voice } = await loadSettings();
    await saveSettings(fast.speak && !isNatural(voice) ? { fast, voice: null } : { fast });
    set({ step: 'ready', part: 1 });
  } catch {
    set({ step: 'failed', part: 1, why: 'The voice doesn’t run on this phone.' });
  }
}

// The app was closed before the test ended. It is offered again, not started alone: if the test itself
// had crashed the app, the app would crash at each start.
if (Native?.ready()) loadSettings().then(s => { if (!s.fast && now.step === 'ready') set({ step: 'none', part: 0 }); });

Native?.addListener('fetched', e => {
  if (e.step === 'ready') check();
  else if (e.step === 'failed') set({ step: e.why === 'Stopped' ? 'none' : 'failed', part: 0, why: e.why });
  else set({ step: e.step as Download['step'], part: e.bytes / Native.size() });
});

function load() {
  set({ step: 'download', part: 0 });
  Native!.fetch();
}

export function getVoice() {
  if (!Native || ['download', 'unpack', 'check'].includes(now.step)) return;
  if (Native.ready()) check();
  else load();
}

export async function removeVoice() {
  await Native?.remove();
  await saveSettings({ fast: null });
  set({ step: 'none', part: 0 });
}

export const useDownload = () => useSyncExternalStore(
  tell => { listeners.add(tell); return () => listeners.delete(tell); }, () => now);
