import { requireOptionalNativeModule } from 'expo';
import { PermissionsAndroid, Platform } from 'react-native';
import { loadSettings } from './settings';

// Listens for "Okay DayPilot". Written in Kotlin: see modules/daypilot-wake. iPhones don't allow this.
const Native = requireOptionalNativeModule<{
  start(onlyCharging: boolean): Promise<void>;
  stop(): Promise<void>;
  pause(): Promise<void>;
  resume(): Promise<void>;
  takeWoken(): Promise<boolean>;
}>('DayPilotWake');

export const canWake = Native !== null;

/** Switches the listener on or off, as Settings says. False means: the microphone isn't allowed. */
export async function applyWake(askMe = false): Promise<boolean> {
  if (!Native || Platform.OS !== 'android') return false;
  const { wake, wakeCharging } = await loadSettings();
  if (!wake) return Native.stop().then(() => true);
  const mic = 'android.permission.RECORD_AUDIO';
  const allowed = askMe ? (await PermissionsAndroid.request(mic)) === 'granted' : await PermissionsAndroid.check(mic);
  if (allowed) await Native.start(wakeCharging);
  return allowed;
}

/** Did "Okay DayPilot" just open the app? Answers yes once. */
export const takeWoken = async () => (await Native?.takeWoken()) ?? false;

/** Frees the microphone for a moment. */
export const pauseWake = async () => { await Native?.pause(); };

/** The conversation is over, so listen for the two words again. */
export const listenAgain = async () => { await Native?.resume(); };
