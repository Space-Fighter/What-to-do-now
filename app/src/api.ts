import { fetch as streamingFetch } from 'expo/fetch';
import type { Answer, Block, Day } from './database';
import { loadSettings } from './settings';
import type { Lesson } from './timetable';

type Plan =
  | { kind: 'same' }
  | { kind: 'new'; etag: string; blocks: Block[] };

export class BadKey extends Error {}
/** The server understood, but said no. Its words are meant for me. */
export class Refused extends Error {}

export async function ask(path: string, options: RequestInit = {}) {
  const { url, key } = await loadSettings();
  const reply = await fetch(url + path, {
    ...options,
    headers: { ...options.headers, Authorization: `Bearer ${key}` },
    cache: 'no-store',
    signal: AbortSignal.timeout(20_000),
  });
  if (reply.status === 401) throw new BadKey('Token not accepted');
  if (!reply.ok && reply.status !== 304) {
    throw new Error(`Server said ${reply.status}`);
  }
  return reply;
}

/** Without a key, for signing in. The server's own words say what went wrong. */
export async function post(url: string, path: string, body: object) {
  const reply = await fetch(url + path, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body),
    signal: AbortSignal.timeout(30_000),
  });
  const answer = await reply.json().catch(() => null);
  if (!reply.ok) throw new Refused(answer?.error?.message ?? `Server said ${reply.status}`);
  return answer;
}

export type Account = {
  id: string; name: string; email: string | null; timezone: string; used_today: number | null;
  thinks?: boolean;                             // false: the server doesn't think for me, so this phone has to
  plus?: boolean;                               // I pay, so Gemini answers
  claude?: { last_used: string | null } | null; // null: my Claude isn't connected
};
export type ClaudeKey = { address: string; key: string };

export const newClaudeKey = async (): Promise<ClaudeKey> => (await ask('/v1/claude-key', { method: 'POST' })).json();
export const removeClaudeKey = async () => { await ask('/v1/claude-key', { method: 'DELETE' }); return null; };

/** Whose key is it? Also with a key that isn't saved yet. */
export async function fetchAccount(url: string, key: string): Promise<Account> {
  const reply = await fetch(`${url}/v1/account`, {
    headers: { Authorization: `Bearer ${key}` }, cache: 'no-store', signal: AbortSignal.timeout(20_000),
  });
  if (reply.status === 401) throw new BadKey('Token not accepted');
  if (!reply.ok) throw new Error(`Server said ${reply.status}`);
  return reply.json();
}

export async function fetchPlan(from: string): Promise<Plan> {
  const { etag } = await loadSettings();
  const reply = await ask(`/v1/sync?from=${from}`,
    { headers: { 'If-None-Match': etag } });

  if (reply.status === 304) return { kind: 'same' };

  const { days } = await reply.json();
  return {
    kind: 'new',
    etag: reply.headers.get('ETag') ?? '',
    blocks: days.flatMap((d: { day: string; blocks: Block[] }) =>
      d.blocks.map(b => ({ ...b, day: d.day }))),
  };
}

export async function sendAnswers(answers: Answer[]): Promise<string[]> {
  const reply = await ask('/v1/progress', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(answers),
  });
  return reply.json();
}

export async function fetchHistory(): Promise<Day[]> {
  return (await ask('/v1/history?days=90')).json();
}

// ---- the assistant

/** One card. I tap a choice, or say something else. */
export type Question = { question: string; choices: string[] };
/** A day that I haven't accepted yet. */
export type DayPlan = { date: string; blocks: { start: string; end: string; title: string; notes: string | null }[] };

/** What the model on this phone has to read, and the grammar that its answer must fit. */
export type Thought = { system: string; prompt: string; form: string };

export type ChatEvent =
  | { type: 'working'; tool: string }
  | { type: 'text'; text: string }
  | { type: 'restart' }
  | { type: 'still' }                       // the line stays open while my phone thinks
  | { type: 'think' } & Thought
  | { type: 'done'; text: string; needs_yes: boolean; changed: boolean; choices?: string[]; questions?: Question[]; plan?: DayPlan[] }
  | { type: 'failed'; text: string };

export type OldMessage = {
  id: string; role: 'me' | 'assistant'; text: string; changed: boolean; needs_yes: boolean; choices?: string[]; at: string;
  questions?: Question[]; plan?: DayPlan[];
};

/** Cuts a stream into events. A piece from the network can end in the middle of one. */
export function readEvents(waiting: string): [events: ChatEvent[], rest: string] {
  const parts = waiting.split('\n\n');
  const rest = parts.pop() ?? '';
  return [parts.filter(p => p.startsWith('data: ')).map(p => JSON.parse(p.slice(6))), rest];
}

/** Sends one message and reports everything that happens, until "done" or "failed". */
export async function chat(id: string, text: string, onEvent: (e: ChatEvent) => void, { skip, canThink = false }: { skip?: string; canThink?: boolean } = {}) {
  const { url, key } = await loadSettings();
  // Expo's fetch hands over the answer piece by piece. React Native's own waits for the end.
  const reply = await streamingFetch(url + '/v1/chat', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json', Authorization: `Bearer ${key}` },
    body: JSON.stringify({ id, text, skip, can_think: canThink }),
    signal: AbortSignal.timeout(200_000),
  });
  if (reply.status === 401) throw new BadKey('Token not accepted');
  if (!reply.ok) {
    const answer = await reply.json().catch(() => null);
    throw new Refused(answer?.error?.message ?? `Server said ${reply.status}`);
  }
  const reader = reply.body!.getReader();
  const decoder = new TextDecoder();
  let waiting = '';
  for (;;) {
    const { done, value } = await reader.read();
    if (done) return;
    const [events, rest] = readEvents(waiting + decoder.decode(value, { stream: true }));
    waiting = rest;
    events.forEach(onEvent);
  }
}

/** What my phone's model wrote. The server carries it out. null: it couldn't. */
export const sendThought = (id: string, answer: string | null) => ask(`/v1/chat/${id}/thought`, send('POST', { answer }));

export async function fetchChat(): Promise<OldMessage[]> {
  return (await ask('/v1/chat?limit=60')).json();
}

export type Memory = {
  facts: { id: string; fact: string }[];
  fixed_times: { id: string; title: string; weekday: number; start: string; end: string }[];
  texts: { id: string; kind: string; title: string; begins: string }[];
};

export async function fetchMemory(): Promise<Memory> {
  return (await ask('/v1/memory')).json();
}

const send = (method: string, body: object) => ({ method, headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) });

export const fetchText = async (id: string): Promise<{ title: string | null; text: string }> => (await ask(`/v1/memory/${id}`)).json();
export const saveFact = (text: string) => ask('/v1/memory', send('POST', { kind: 'fact', text }));
export const saveText = (title: string, text: string) => ask('/v1/memory', send('POST', { kind: 'file', title: title || null, text }));
export const saveTimetable = (lessons: Lesson[]) => ask('/v1/fixed-times', send('POST', lessons));

export type CalendarEvent = { phone_id: string; title: string; day: string; start: string; end: string; can_change: boolean };
/** What the assistant changed in my calendar. The phone still has to do it. */
export type Wish = { id: string; phone_id: string; wish: 'move' | 'delete'; day: string; start: string; end: string };
export const sendCalendar = async (events: CalendarEvent[], done: string[]): Promise<Wish[]> =>
  (await (await ask('/v1/calendar', send('PUT', { events, done }))).json()).wishes;
export const forgetCalendar = () => ask('/v1/calendar', { method: 'DELETE' });

export async function forget(id: string) {
  await ask(`/v1/memory/${id}`, { method: 'DELETE' });
}
