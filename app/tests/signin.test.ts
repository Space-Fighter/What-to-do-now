import { createHash, randomBytes } from 'node:crypto';
import { beforeEach, expect, test, vi } from 'vitest';

let settings: Record<string, any>;
let opened = '', result: object = {}, offline = false;
const calls: string[] = [];

vi.mock('../frontend-controls.json', () => ({ default: { server: 'https://goof.example' } }));
vi.mock('expo-crypto', () => ({
  getRandomBytes: (n: number) => randomBytes(n),
  digestStringAsync: async (_: string, text: string) => createHash('sha256').update(text).digest('base64'),
  CryptoDigestAlgorithm: { SHA256: '' }, CryptoEncoding: { BASE64: '' },
}));
vi.mock('expo-router', () => ({ router: { push: (to: object) => calls.push(JSON.stringify(to)) } }));
vi.mock('expo-web-browser', () => ({ openAuthSessionAsync: async (page: string) => { opened = page; return result; } }));
vi.mock('react-native', () => ({ Platform: { OS: 'ios' } }));
vi.mock('../src/alarms', () => ({ resetAlarms: async (all: unknown[]) => { calls.push(`alarms ${all.length}`); } }));
vi.mock('../src/kept', () => ({ forgetPhotos: () => {} }));
vi.mock('../src/database', () => ({ clearAll: async () => { calls.push('clear'); } }));
vi.mock('../src/settings', () => ({ loadSettings: async () => settings, saveSettings: async (s: object) => { settings = { ...settings, ...s }; } }));
vi.mock('../src/sync', () => ({ connectTo: async (_: string, key: string) => { calls.push(`connect ${key}`); }, stopSync: async () => {}, sync: async () => {}, waitFor: async () => {} }));
vi.mock('../src/api', () => ({
  Refused: class extends Error {},
  ask: async (path: string) => { if (offline) throw new Error('offline'); calls.push(path); },
  post: async (_: string, path: string, body: object) => { calls.push(`${path} ${JSON.stringify(body)}`); return { key: 'k' }; },
}));

const { deleteAccount, finish, openProvider, signOut } = await import('../src/signin');
beforeEach(() => { calls.length = 0; offline = false; result = {}; settings = { verifier: '', url: 'https://goof.example', key: 'k', account: 'ana' }; });

test('only the fingerprint of my secret goes to the browser', async () => {
  await openProvider('google');
  const asked = new URL(opened).searchParams;
  expect(settings.verifier).toMatch(/^[0-9a-f]{64}$/);
  expect(asked.get('challenge')).toBe(createHash('sha256').update(settings.verifier).digest('base64url'));
  expect(opened).not.toContain(settings.verifier);
});

test('the iPhone hands the code on', async () => {
  result = { type: 'success', url: 'daygoof://signed-in?code=a%2Bb' };
  await openProvider('apple');
  expect(calls).toEqual([JSON.stringify({ pathname: '/signed-in', params: { code: 'a+b' } })]);
});

test('a code that I didn’t ask for does nothing', async () => {
  await expect(finish('somebody else’s')).rejects.toThrow('didn’t start on this phone');
  expect(calls).toEqual([]);
});

test('a secret works once', async () => {
  settings.verifier = 'v';
  await finish('c');
  expect(calls).toEqual(['/v1/auth/finish {"code":"c","verifier":"v"}', 'connect k']);
  expect(settings.verifier).toBe('');
});

test('signing out leaves nothing behind, also without internet', async () => {
  offline = true;
  await signOut();
  expect(calls).toEqual(['clear', 'alarms 0']);
  expect(settings).toMatchObject({ url: '', key: '', account: '', onboarded: false });
});

test('an account that couldn’t be deleted stays on the phone', async () => {
  offline = true;
  await expect(deleteAccount()).rejects.toThrow();
  expect(settings.key).toBe('k');
  offline = false;
  await deleteAccount();
  expect(calls).toEqual(['/v1/account', 'clear', 'alarms 0']);
});
