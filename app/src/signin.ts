// Signing in, signing out and leaving. The server does the hard part; the phone only keeps one secret.
import * as Crypto from 'expo-crypto';
import { router } from 'expo-router';
import * as WebBrowser from 'expo-web-browser';
import { Platform } from 'react-native';
import { resetAlarms } from './alarms';
import { ask, post, Refused } from './api';
import { clearAll } from './database';
import { forgetPhotos } from './kept';
import { loadSettings, saveSettings } from './settings';
import { SERVER } from './shared';
import { connectTo, stopSync, sync, waitFor } from './sync';

export type Ways = { google: boolean; apple: boolean; email: boolean };
const zone = () => Intl.DateTimeFormat().resolvedOptions().timeZone;

/** Which buttons to show. A sleeping server needs up to a minute, so this waits for it. */
export async function ways(onWaiting?: () => void): Promise<Ways> {
  await waitFor(SERVER, onWaiting);
  return (await fetch(`${SERVER}/v1/auth/ways`, { cache: 'no-store' })).json();
}

const forAddress = (base64: string) => base64.replace(/\+/g, '-').replace(/\//g, '_').replace(/=+$/, '');

/** Opens Google's or Apple's own page. I type my password there, so DayGoof never sees it. */
export async function openProvider(way: 'google' | 'apple') {
  // 32 random bytes. Only their fingerprint leaves the phone, so a stolen code is worth nothing.
  const verifier = Array.from(Crypto.getRandomBytes(32), b => b.toString(16).padStart(2, '0')).join('');
  const challenge = forAddress(await Crypto.digestStringAsync(
    Crypto.CryptoDigestAlgorithm.SHA256, verifier, { encoding: Crypto.CryptoEncoding.BASE64 }));
  await saveSettings({ verifier });  // Android may end the app while the browser is open

  const page = `${SERVER}/v1/auth/${way}/start?challenge=${challenge}&timezone=${encodeURIComponent(zone())}`;
  const result = await WebBrowser.openAuthSessionAsync(page, 'daygoof://signed-in');
  // Android opens the page signed-in by itself. The iPhone hands the address back to me.
  if (Platform.OS === 'ios' && result.type === 'success') {
    const facts = Object.fromEntries(new URL(result.url).searchParams);
    router.push({ pathname: '/signed-in', params: facts });
  }
}

/** Turns the code from the browser into this phone's key. */
export async function finish(code: string) {
  const { verifier } = await loadSettings();
  if (!verifier) throw new Refused('This sign-in didn’t start on this phone. Please try again.');
  const { key } = await post(SERVER, '/v1/auth/finish', { code, verifier });
  await saveSettings({ verifier: '' });
  await connectTo(SERVER, key);
}

export const sendCode = (email: string) => post(SERVER, '/v1/auth/email', { email });

export async function checkCode(email: string, code: string) {
  const { key } = await post(SERVER, '/v1/auth/email/check', { email, code, timezone: zone() });
  await connectTo(SERVER, key);
}

/** Nothing of this person stays on the phone. The look and the sounds do. */
async function empty() {
  await stopSync();
  await saveSettings({ url: '', key: '', etag: '', lastSync: '', account: '', needsNewKey: false, onboarded: false, welcomeStep: 4 });
  await clearAll();
  forgetPhotos();
  await saveSettings({ calendarRead: false, calendarInto: '' });
  await resetAlarms([]);
}

export async function signOut() {
  await sync().catch(() => {});  // my last presses still go out
  await ask('/v1/auth/sign-out', { method: 'POST' }).catch(() => {});  // offline? Then only this phone forgets the key
  await empty();
}

export async function deleteAccount() {
  await ask('/v1/account', { method: 'DELETE' });  // must work, or the account would still be there
  await empty();
}
