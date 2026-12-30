import { randomUUID } from 'expo-crypto';
import { resetAlarms } from './alarms';
import { BadKey, fetchAccount, fetchHistory, fetchPlan, sendAnswers } from './api';
import {
  addToOutbox, clearAll, removeFromOutbox, replaceAll, replaceDays,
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

/** A free server sleeps, and can need a minute to wake up. */
export async function waitFor(url: string, onWaiting = () => {}) {
  const until = Date.now() + 90_000;
  for (;;) {
    try {
      const reply = await fetch(`${url}/ready`, { cache: 'no-store', signal: AbortSignal.timeout(30_000) });
      if (reply.ok) return;
    } catch {}
    if (Date.now() > until) throw new Error('The server doesn’t answer. Is this phone online?');
    onWaiting();
    await pause(3000);
  }
}

/** A sync with the old key must not mix with what comes next. */
export async function stopSync() {
  await running?.catch(() => {});
}

/** Moves the phone to this server and key, but only if they work. */
export async function connectTo(address: string, key: string, onWaiting = () => {}) {
  const url = cleanAddress(address);
  if (!url) throw new Error('This isn’t a server address. It starts with https://');
  key = key.trim();
  await waitFor(url, onWaiting);
  let id: string;
  try {
    ({ id } = await fetchAccount(url, key));
  } catch (e) {
    throw e instanceof BadKey ? new Error('The server doesn’t know this key. Is it the device key?') : e;
  }
  if ((await loadSettings()).account !== id) {
    await sync().catch(() => {});  // the last presses still belong to the old account
    await clearAll();
  }
  await stopSync();
  await saveSettings({ url, key, etag: '', account: id, needsNewKey: false });
  await sync().catch(() => {});  // the key works, so a bad moment now only means: a little later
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
