import { beforeEach, expect, test, vi } from 'vitest';

// A pretend server and a pretend database, so the order of the steps can be checked.
const log: string[] = [];
let outbox: { id: string; block_id: string; action: string; at: string }[] = [];
let server: 'new' | 'same' | 'down' = 'new';

vi.mock('expo-crypto', () => ({ randomUUID: () => 'press-1' }));
vi.mock('../src/alarms', () => ({ resetAlarms: async () => { log.push('alarms'); } }));
let settings = { url: 'https://x', key: 'old', account: 'ana' };
vi.mock('../src/settings', () => ({ loadSettings: async () => settings, saveSettings: async (s: object) => { settings = { ...settings, ...s }; } }));
vi.mock('../src/kept', () => ({ forgetPhotos: () => {} }));
vi.mock('../src/calendar', () => ({ syncCalendar: async () => { log.push('calendar'); } }));
vi.mock('../src/database', () => ({
  waiting: async () => [...outbox],
  addToOutbox: async (a: (typeof outbox)[0]) => { outbox.push(a); },
  removeFromOutbox: async (ids: string[]) => { outbox = outbox.filter(a => !ids.includes(a.id)); },
  replaceAll: async () => { log.push('replace'); },
  replaceDays: async () => {},
  setStatus: async (id: string, status: string) => { log.push(`${id} ${status}`); },
  upcoming: async () => [],
  clearAll: async () => { log.push('clear'); outbox = []; },
}));
vi.mock('../src/api', () => ({
  BadKey: class extends Error {},
  fetchHistory: async () => [],
  fetchAccount: async (_url: string, key: string) => {
    if (key === 'wrong') throw new (await import('../src/api')).BadKey();
    return { id: key === 'bob’s' ? 'bob' : 'ana' };
  },
  sendAnswers: async (all: typeof outbox) => {
    if (server === 'down') throw new Error('offline');
    log.push('send');
    return all.map(a => a.id);
  },
  fetchPlan: async () => {
    if (server === 'down') throw new Error('offline');
    log.push('fetch');
    return server === 'new' ? { kind: 'new', etag: '1', blocks: [] } : { kind: 'same' };
  },
}));

vi.stubGlobal('fetch', async () => ({ ok: true }));
const { answer, connectTo, sync } = await import('../src/sync');
beforeEach(() => { log.length = 0; outbox = []; server = 'new'; settings = { url: 'https://x', key: 'old', account: 'ana' }; });

test('answers go out before the plan comes in', async () => {
  outbox = [{ id: 'p', block_id: 'b', action: 'done', at: '' }];
  await sync();
  expect(log).toEqual(['send', 'fetch', 'replace', 'alarms', 'calendar']);
  expect(outbox).toEqual([]);
});

test('an unchanged plan is not written again', async () => {
  server = 'same';
  await sync();
  expect(log).toEqual(['fetch', 'alarms', 'calendar']);
});

test('a change during a sync gets a sync of its own', async () => {
  const first = sync();
  await vi.waitFor(() => expect(log).toContain('fetch'));
  await sync();  // the first one fetched the plan before my change
  await first;
  expect(log.filter(l => l === 'fetch')).toHaveLength(2);
});

test('syncs take turns, and all who wait share one', async () => {
  await Promise.all([sync(), sync(), sync(), sync()]);
  expect(log).toEqual(['fetch', 'replace', 'alarms', 'calendar', 'fetch', 'replace', 'alarms', 'calendar']);
});

test('a press without internet waits in the outbox', async () => {
  server = 'down';
  await answer('b', 'done');
  await sync().catch(() => {});
  expect(log).toEqual(['b done']);
  expect(outbox).toHaveLength(1);
  server = 'new';
  await sync();
  expect(outbox).toHaveLength(0);
});

test('snooze leaves the task open', async () => {
  await answer('b', 'snooze');
  await sync();
  expect(log).not.toContain('b snooze');
});

const press = { id: 'p', block_id: 'b', action: 'done', at: '' };

test('another person never gets the presses of the last one', async () => {
  outbox = [press];
  await connectTo('https://x.example', 'bob’s');
  expect(log).toEqual(['send', 'fetch', 'replace', 'alarms', 'calendar', 'clear', 'fetch', 'replace', 'alarms', 'calendar']);
  expect(settings).toMatchObject({ url: 'https://x.example', key: 'bob’s', account: 'bob' });
});

test('and offline, they are thrown away, not sent under a new name', async () => {
  outbox = [press];
  server = 'down';
  await connectTo('https://x.example', 'bob’s');
  expect(outbox).toEqual([]);
});

test('signing in again as the same person keeps them', async () => {
  outbox = [press];
  await connectTo('https://x.example', 'new');
  expect(log).toEqual(['send', 'fetch', 'replace', 'alarms', 'calendar']);
});

test('a wrong key changes nothing', async () => {
  await expect(connectTo('https://x.example', 'wrong')).rejects.toThrow('doesn’t know this key');
  expect(settings.key).toBe('old');
});
