import { randomUUID } from 'expo-crypto';
import { resetAlarms } from './alarms';
import { BadKey, fetchHistory, fetchPlan, sendAnswers } from './api';
import {
  addToOutbox, removeFromOutbox, replaceAll, replaceDays,
  setStatus, upcoming, waiting,
} from './database';
import { cleanAddress } from './address';
import { isSample } from './sample';
import { loadSettings, saveSettings } from './settings';
import { today } from './time';

async function exchange() {
  const answers = await waiting();
  if (answers.length > 0) {
    const savedIds = await sendAnswers(answers);
    await removeFromOutbox(savedIds);
  }

  const plan = await fetchPlan(today());
  if (plan.kind === 'new') {
    await replaceAll(plan.blocks);
    for (const a of await waiting()) await showAnswer(a.block_id, a.action);
    await saveSettings({ etag: plan.etag });
  }
  await resetAlarms(await upcoming());
}

let running: Promise<void> | null = null;

/** Two syncs at once would undo each other, so a second one joins the first. */
export function sync(): Promise<void> {
  running ??= syncNow().finally(() => { running = null; });
  return running;
}

async function syncNow() {
  if (!(await loadSettings()).url) return;
  try {
    await exchange();
    await saveSettings({ needsNewKey: false, lastSync: new Date().toISOString() });
  } catch (e) {
    if (e instanceof BadKey) await saveSettings({ needsNewKey: true });
    throw e;
  }
}

const pause = (ms: number) => new Promise(done => setTimeout(done, ms));

/** Tries a server, and keeps it only if it works. A free server can need a minute to wake up. */
export async function connectTo(address: string, key: string, onWaiting = () => {}) {
  const url = cleanAddress(address);
  if (!url) throw new Error('This isn’t a server address. It starts with https://');
  const { url: oldUrl, key: oldKey, etag: oldEtag, needsNewKey } = await loadSettings();
  const until = Date.now() + 90_000;
  for (;;) {
    try {
      const reply = await fetch(`${url}/ready`, { cache: 'no-store', signal: AbortSignal.timeout(30_000) });
      if (reply.ok) break;
    } catch {}
    if (Date.now() > until) throw new Error('The server doesn’t answer. Is it running, and is this phone online?');
    onWaiting();
    await pause(3000);
  }
  if (running) await running.catch(() => {});  // a sync with the old server must not mix with this one
  await saveSettings({ url, key: key.trim(), etag: '' });
  try {
    await sync();
  } catch (e) {
    await saveSettings({ url: oldUrl, key: oldKey, etag: oldEtag, needsNewKey });
    throw e instanceof BadKey ? new Error('The server doesn’t know this key. Is it the device key?') : e;
  }
}

export async function syncHistory() {
  await replaceDays(await fetchHistory());
}

/** Snooze is not a final answer, so the task stays open. */
async function showAnswer(blockId: string, action: string) {
  if (action !== 'snooze') await setStatus(blockId, action);
}

export async function answer(blockId: string, action: string) {
  if (isSample(blockId)) return showAnswer(blockId, action);
  await addToOutbox({
    id: randomUUID(), block_id: blockId, action,
    at: new Date().toISOString(),
  });
  await showAnswer(blockId, action);
  sync().catch(() => {});  // no internet? The outbox keeps it
}
