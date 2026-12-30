import * as SecureStore from 'expo-secure-store';
import { useEffect, useState } from 'react';

export type Mode = 'dark' | 'light';
export type Settings = {
  url: string;           // where my server is
  key: string;           // my secret device key
  etag: string;          // the version of the plan that the phone has
  lastSync: string;      // when that was
  account: string;       // whose plan this is
  verifier: string;      // my secret while a sign-in is open in the browser
  needsNewKey: boolean;  // the server refused the key
  voice: string | null;  // 'natural:5' or a voice of the phone. null means: the best one
  fast: { hear: boolean; speak: boolean } | null;  // is this phone fast enough for the natural voice? null: not measured
  brain: 'ready' | 'slow' | null;  // the AI model on this phone. null: not loaded or not tested
  brainLater: boolean;   // I said "Not now" to it
  voiceLater: boolean;   // I said "Not now" to the natural voice
  rate: number;          // speaking speed, 1 is normal
  sound: string;         // 'phone' is the phone's own alarm sound
  theme: Mode | 'system' | null;           // null means: as in frontend-controls.json
  scene: Partial<Record<Mode, string>>;    // the photo I chose for each mode
  chatBox: string;       // the boxes in Talk: 'solid' follows the theme, 'glass', or a colour such as '#123a4a'
  calendarRead: boolean; // plan around the events of my calendar
  calendarInto: string;  // the calendar that gets a copy of my plan. '' means none
  wake: boolean;         // listen for "Okay DayGoof"
  wakeCharging: boolean; // but only while charging
  onboarded: boolean;    // the welcome is finished, or I skipped it
  welcomeStep: number;   // where I was in it, because fixing something leads out of the app
};

const empty: Settings = {
  url: '', key: '', etag: '', lastSync: '', account: '', verifier: '',
  needsNewKey: false, voice: null, fast: null, brain: null, brainLater: false, voiceLater: false, rate: 1, sound: 'phone',
  theme: null, scene: {}, chatBox: 'solid', calendarRead: false, calendarInto: '', wake: false, wakeCharging: false,
  onboarded: false, welcomeStep: 0,
};

// Encrypted by the phone. It must be readable while the phone is locked,
// because the background sync needs the key.
const options = { keychainAccessible: SecureStore.AFTER_FIRST_UNLOCK };

let saved: Settings | null = null;
const listeners = new Set<(s: Settings) => void>();

export async function loadSettings(): Promise<Settings> {
  if (!saved) {
    const text = await SecureStore.getItemAsync('settings', options);
    saved ??= { ...empty, ...(text ? JSON.parse(text) : {}) };
  }
  return saved!;
}

export async function saveSettings(change: Partial<Settings>) {
  saved = { ...(await loadSettings()), ...change };
  listeners.forEach(tell => tell(saved!));
  await SecureStore.setItemAsync('settings', JSON.stringify(saved), options);
}

/** Every screen that uses this updates when a setting changes. */
export function useSettings(): Settings {
  const [settings, set] = useState(saved ?? empty);
  useEffect(() => {
    listeners.add(set);
    loadSettings().then(set);
    return () => { listeners.delete(set); };
  }, []);
  return settings;
}
