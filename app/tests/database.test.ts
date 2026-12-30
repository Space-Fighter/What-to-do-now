import { expect, test, vi } from 'vitest';

// A pretend SQLite that behaves like the real one: it reports the change before the rows are saved.
let saved: string[] = ['old'];
const listeners = new Set<() => void>();
vi.mock('expo-sqlite', () => ({
  addDatabaseChangeListener: (tell: () => void) => { listeners.add(tell); return { remove: () => listeners.delete(tell) }; },
  openDatabaseSync: () => ({
    execSync: () => {},
    getAllAsync: async () => [...saved],
    withExclusiveTransactionAsync: async (work: (tx: object) => Promise<void>) => {
      const rows: string[] = [];
      await work({ execAsync: async () => {}, runAsync: async (sql: string, id: string) => { if (sql.startsWith('insert')) rows.push(id); } });
      listeners.forEach(tell => tell());  // too early
      await new Promise(done => setTimeout(done, 5));
      saved = rows;
    },
  }),
}));

let shown: unknown;
vi.mock('react', () => ({ useState: (first: unknown) => [first, (now: unknown) => { shown = now; }], useEffect: (run: () => void) => { run(); } }));
const { replaceAll, useBlocks } = await import('../src/database');

test('Today shows a new task as soon as it is saved', async () => {
  useBlocks('2026-12-30');
  await vi.waitFor(() => expect(shown).toEqual(['old']));
  await replaceAll([{ id: 'new', day: '2026-12-30', start: '10:00', end: '11:00', title: 'Gym', category: 'other', notes: null, status: null }]);
  await vi.waitFor(() => expect(shown).toEqual(['new']));
});
