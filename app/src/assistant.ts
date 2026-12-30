// The conversation with the assistant. Talk and the lock screen share it.
import { randomUUID } from 'expo-crypto';
import { useSyncExternalStore } from 'react';
import { BadKey, chat, fetchChat, Refused } from './api';
import { blocksOf, type Block } from './database';
import { loadSettings } from './settings';
import { keyProblem } from './shared';
import { syncSurely } from './sync';
import { today } from './time';
import { Speaker } from './voice';

export type Line = {
  id: string; role: 'me' | 'assistant'; text: string;
  state?: 'writing' | 'unsent'; changed?: boolean; needsYes?: boolean;
  choices?: string[];  // answers to tap
};
export type Move = { title: string; before: string; after: string };

let lines: Line[] = [];
let whose = '';  // the account these lines belong to
const listeners = new Set<() => void>();

function set(next: Line[]) {
  lines = next;
  listeners.forEach(tell => tell());
}
const change = (id: string, part: Partial<Line>) =>
  set(lines.map(l => (l.id === id ? { ...l, ...part } : l)));

export const useLines = () => useSyncExternalStore(
  tell => { listeners.add(tell); return () => listeners.delete(tell); },
  () => lines);

/** The old messages are on the server. */
export async function loadLines() {
  const { url, account } = await loadSettings();
  if (whose !== account) { whose = account; set([]); }  // somebody else has signed in
  if (!url || lines.some(l => l.state)) return;
  const old = await fetchChat();
  if (lines.some(l => l.state)) return;  // I began to talk while they were loading
  set(old.map((m): Line => ({ id: m.id, role: m.role, text: m.text, changed: m.changed, needsYes: m.needs_yes, choices: m.choices })));
}

/** What moved, for the lock screen: LeetCode 14:00 to 14:30. */
export function moves(before: Block[], after: Block[]): Move[] {
  const old = new Map(before.map(b => [b.id, b]));
  return after.flatMap(b => {
    const was = old.get(b.id);
    if (!was) return [{ title: b.title, before: '', after: b.start }];
    if (was.start !== b.start) return [{ title: b.title, before: was.start, after: b.start }];
    if (was.end !== b.end) return [{ title: `${b.title} ends`, before: was.end, after: b.end }];
    return [];
  });
}

const WORKING: Record<string, string> = {
  search_memory: 'Looking in my memory', save_document: 'Saving it', remember_fact: 'Remembering that',
  add_note: 'Remembering that', get_fixed_times: 'Looking at your fixed times',
};

type Options = {
  aloud?: boolean; onSpoken?: (reply: Reply) => void; again?: string;
  skip?: string;           // the task that I skipped. The server argues once
  open?: () => boolean;    // no means: I left, so don't speak anymore
};
export type Reply = { text: string; changed: boolean; needsYes: boolean; choices: string[]; moves: Move[]; ok: boolean };

/** Sends a message and follows the answer until its end. `again` repeats a message that didn't arrive. */
export async function ask(text: string, { aloud = false, onSpoken, again, skip, open = () => true }: Options = {}): Promise<Reply> {
  const id = again ?? randomUUID();  // the same id again, so nothing is done twice
  const answerId = `${id}/answer`;
  set([...lines.filter(l => l.id !== id && l.id !== answerId),
    { id, role: 'me', text }, { id: answerId, role: 'assistant', text: '', state: 'writing' }]);

  let written = '';
  let last: Reply = { text: '', changed: false, needsYes: false, choices: [], moves: [], ok: false };
  const speaker = aloud ? new Speaker(() => onSpoken?.(last)) : null;
  const before = await blocksOf(today());

  try {
    if (!(await loadSettings()).url) throw new Refused('Please sign in first. You find it in Settings.');
    await chat(id, text, e => {
      if (e.type === 'working') {
        if (!written) change(answerId, { text: `${WORKING[e.tool] ?? 'Changing your plan'}…` });
      } else if (e.type === 'text') {
        written += e.text;
        change(answerId, { text: written });
        if (open()) speaker?.add(e.text);
      } else if (e.type === 'restart') {
        written = '';
        speaker?.restart();
      } else {
        const done = e.type === 'done';
        last = { text: e.text, changed: done && e.changed, needsYes: done && e.needs_yes, choices: (done && e.choices) || [], moves: [], ok: done };
      }
    }, skip);
    if (!last.text) throw new Error('The answer broke off.');
  } catch (e) {
    speaker?.stop();
    syncSurely().catch(() => {});  // the line may have broken after the plan was changed
    if (skip) {  // the skip itself is saved on the phone, so there is nothing to repeat
      set(lines.filter(l => l.id !== id && l.id !== answerId));
      return last;
    }
    const why = e instanceof Refused ? e.message
      : e instanceof BadKey ? keyProblem((await loadSettings()).url)
      : 'I can’t reach DayGoof. Your alarms still ring.';
    set(lines.filter(l => l.id !== answerId).map((l): Line => (l.id === id ? { ...l, state: 'unsent' } : l))
      .concat({ id: answerId, role: 'assistant', text: why }));
    if (aloud && open()) new Speaker(() => onSpoken?.(last)).end(why);
    return { ...last, text: why };
  }

  if (open()) speaker?.end(last.text);
  else speaker?.stop();
  change(answerId, { text: last.text, state: undefined, changed: last.changed, needsYes: last.needsYes, choices: last.choices });
  if (last.changed && !skip) {  // the button already started a sync after a skip
    await syncSurely().catch(() => {});  // new times also mean new alarms
    last.moves = moves(before, await blocksOf(today()));
  }
  return last;
}
