import type { Answer, Block, Day } from './database';
import { loadSettings } from './settings';

type Plan =
  | { kind: 'same' }
  | { kind: 'new'; etag: string; blocks: Block[] };

export class BadKey extends Error {}

async function ask(path: string, options: RequestInit = {}) {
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
