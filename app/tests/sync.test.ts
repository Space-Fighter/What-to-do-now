import { beforeEach, expect, test, vi } from 'vitest';

// A pretend server and a pretend database, so the order of the steps can be checked.
const log: string[] = [];
let outbox: { id: string; block_id: string; action: string; at: string }[] = [];
let server: 'new' | 'same' | 'down' = 'new';

vi.mock('expo-crypto', () => ({ randomUUID: () => 'press-1' }));
vi.mock('../src/alarms', () => ({ resetAlarms: async () => { log.push('alarms'); } }));
vi.mock('../src/settings', () => ({ loadSettings: async () => ({ url: 'https://x' }), saveSettings: async () => {} }));
vi.mock('../src/database', () => ({
  waiting: async () => [...outbox],
  addToOutbox: async (a: (typeof outbox)[0]) => { outbox.push(a); },
  removeFromOutbox: async (ids: string[]) => { outbox = outbox.filter(a => !ids.includes(a.id)); },
  replaceAll: async () => { log.push('replace'); },
  replaceDays: async () => {},
  setStatus: async (id: string, status: string) => { log.push(`${id} ${status}`); },
  upcoming: async () => [],
}));
vi.mock('../src/api', () => ({
  BadKey: class extends Error {},
  fetchHistory: async () => [],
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

const { answer, sync } = await import('../src/sync');
beforeEach(() => { log.length = 0; outbox = []; server = 'new'; });

test('answers go out before the plan comes in', async () => {
  outbox = [{ id: 'p', block_id: 'b', action: 'done', at: '' }];
  await sync();
  expect(log).toEqual(['send', 'fetch', 'replace', 'alarms']);
  expect(outbox).toEqual([]);
});

test('an unchanged plan is not written again', async () => {
  server = 'same';
  await sync();
  expect(log).toEqual(['fetch', 'alarms']);
});

test('two syncs at once become one', async () => {
  await Promise.all([sync(), sync()]);
  expect(log.filter(l => l === 'fetch')).toHaveLength(1);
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
