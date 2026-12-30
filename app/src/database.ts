import * as SQLite from 'expo-sqlite';
import { useEffect, useState } from 'react';

export type Block = {
  id: string; day: string; start: string; end: string;
  title: string; category: string;
  notes: string | null; status: string | null;
};
export type Answer = { id: string; block_id: string; action: string; at: string };
export type Day = { day: string; total: number; done: number; percent_done: number };

const db = SQLite.openDatabaseSync('daygoof.db',
  { enableChangeListener: true });

// The screens read while a sync writes. WAL allows both at once.
// Two writers still take turns: each waits up to 5 seconds for the other.
const WAIT = 'pragma busy_timeout = 5000';

db.execSync(`
  pragma journal_mode = wal;
  ${WAIT};
  create table if not exists blocks (
    id text primary key, day text, start text, "end" text,
    title text, category text, notes text, status text);
  create table if not exists outbox (
    id text primary key, block_id text, action text, at text);
  create table if not exists days (
    day text primary key, total integer, done integer, percent_done integer);
`);

export const blocksOf = (day: string) =>
  db.getAllAsync<Block>(
    'select * from blocks where day = ? order by start', day);

export const blockById = (id: string) =>
  db.getFirstAsync<Block>('select * from blocks where id = ?', id);

export const upcoming = () =>
  db.getAllAsync<Block>(
    'select * from blocks where status is null order by day, start');

export async function replaceAll(blocks: Block[]) {
  await db.withExclusiveTransactionAsync(async (tx) => {
    await tx.execAsync(WAIT);
    await tx.runAsync('delete from blocks');
    for (const b of blocks) {
      await tx.runAsync(
        'insert into blocks values (?, ?, ?, ?, ?, ?, ?, ?)',
        b.id, b.day, b.start, b.end,
        b.title, b.category, b.notes, b.status);
    }
  });
}

export const setStatus = (id: string, status: string) =>
  db.runAsync('update blocks set status = ? where id = ?', status, id);

// ---- presses that the server hasn't confirmed yet

export const waiting = () =>
  db.getAllAsync<Answer>('select * from outbox order by at');

export const addToOutbox = (a: Answer) =>
  db.runAsync('insert into outbox values (?, ?, ?, ?)',
    a.id, a.block_id, a.action, a.at);

export async function removeFromOutbox(ids: string[]) {
  for (const id of ids) {
    await db.runAsync('delete from outbox where id = ?', id);
  }
}

// ---- past days, for the History screen

export const pastDays = () =>
  db.getAllAsync<Day>('select * from days order by day desc');

export async function replaceDays(days: Day[]) {
  await db.withExclusiveTransactionAsync(async (tx) => {
    await tx.execAsync(WAIT);
    await tx.runAsync('delete from days');
    for (const d of days) {
      await tx.runAsync('insert into days values (?, ?, ?, ?)',
        d.day, d.total, d.done, d.percent_done);
    }
  });
}

/** For the next person on this phone. */
export const clearAll = () =>
  db.execAsync('delete from blocks; delete from outbox; delete from days');

// ---- live answers: the screen updates when the table does

function useLive<T>(ask: () => Promise<T>, first: T, key: string): T {
  const [answer, setAnswer] = useState(first);

  useEffect(() => {
    let current = true;
    const load = () => {
      ask().then(a => { if (current) setAnswer(a); });
    };
    load();
    const listener = SQLite.addDatabaseChangeListener(load);
    return () => { current = false; listener.remove(); };
  }, [key]);

  return answer;
}

export const useBlocks = (day: string) =>
  useLive(() => blocksOf(day), null as Block[] | null, day);  // null: still loading

export const useBlock = (id: string) =>
  useLive(() => blockById(id), null as Block | null, id);

export const useDays = () =>
  useLive(pastDays, [] as Day[], 'days');
