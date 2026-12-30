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
  create table if not exists calendar_links (
    block_id text primary key, event_id text, day text, looks text);
`);

export const blocksOf = (day: string) =>
  db.getAllAsync<Block>(
    'select * from blocks where day = ? order by start', day);

export const blockById = (id: string) =>
  db.getFirstAsync<Block>('select * from blocks where id = ?', id);

export const upcoming = () =>
  db.getAllAsync<Block>(
    'select * from blocks where status is null order by day, start');

// SQLite reports a change before the transaction is saved. A screen that reads at that
// moment still gets the old rows. So each writer here also tells the screens afterwards.
const readers = new Set<() => void>();
const saved = () => readers.forEach(read => read());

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
  saved();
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

// ---- which event in my calendar is the copy of which task

/** `looks` is what the event says. If the task says something else now, the event is out of date. */
export type Link = { block_id: string; event_id: string; day: string; looks: string };
export const links = () => db.getAllAsync<Link>('select * from calendar_links');
export const saveLink = (l: Link) =>
  db.runAsync('insert or replace into calendar_links values (?, ?, ?, ?)', l.block_id, l.event_id, l.day, l.looks);
export const removeLink = (blockId: string) => db.runAsync('delete from calendar_links where block_id = ?', blockId);
export const blocksFrom = (day: string) => db.getAllAsync<Block>('select * from blocks where day >= ? order by day, start', day);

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
  saved();
}

/** For the next person on this phone. */
export async function clearAll() {
  await db.execAsync('delete from blocks; delete from outbox; delete from days; delete from calendar_links');
  saved();
}

// ---- live answers: the screen updates when the table does

function useLive<T>(ask: () => Promise<T>, first: T, key: string): T {
  const [answer, setAnswer] = useState(first);

  useEffect(() => {
    let newest = 0;  // an older, slower read must not overwrite a newer one
    const load = () => {
      const mine = ++newest;
      ask().then(a => { if (mine === newest) setAnswer(a); });
    };
    load();
    readers.add(load);
    const listener = SQLite.addDatabaseChangeListener(load);
    return () => { newest = -1; readers.delete(load); listener.remove(); };
  }, [key]);

  return answer;
}

export const useBlocks = (day: string) =>
  useLive(() => blocksOf(day), null as Block[] | null, day);  // null: still loading

export const useBlock = (id: string) =>
  useLive(() => blockById(id), null as Block | null, id);

export const useDays = () =>
  useLive(pastDays, [] as Day[], 'days');
