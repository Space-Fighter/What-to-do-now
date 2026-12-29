import { randomUUID } from 'expo-crypto';
import { resetAlarms } from './alarms';
import { BadKey, fetchHistory, fetchPlan, sendAnswers } from './api';
import {
  addToOutbox, removeFromOutbox, replaceAll, replaceDays,
  setStatus, upcoming, waiting,
} from './database';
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
