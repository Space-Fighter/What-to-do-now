// The free brain: an AI model that runs on this phone. The server says what to read and checks what comes back,
// see server/src/phone.py. Nothing that it thinks costs money, and no AI company sees it.
import { initLlama, type LlamaContext } from 'llama.rn';
import { useSyncExternalStore } from 'react';
import { fetchAccount, type Thought } from './api';
import { Native } from './engine';
import { loadSettings, saveSettings } from './settings';

// Both are open and free, also in a paid app (Apache 2.0). Pinned to one version each, and checked after the download.
const HOME = 'https://huggingface.co/unsloth';
const LARGE = {
  name: 'gemma-4-e2b.gguf', bytes: 2_186_186_784, sha256: '0a5bbc20f91f92da96ab4870fa71b356c45b8500a7b8b9c3e0eb48359b72da28',
  address: `${HOME}/gemma-4-E2B-it-qat-mobile-GGUF/resolve/46af839dc23aceb4b965ab640dae7fc1bea39bba/gemma-4-E2B-it-qat-UD-Q2_K_XL.gguf`,
};
const SMALL = {
  name: 'qwen-3.5-0.8b.gguf', bytes: 532_517_120, sha256: 'bd258782e35f7f458f8aced1adc053e6e92e89bc735ba3be89d38a06121dc517',
  address: `${HOME}/Qwen3.5-0.8B-GGUF/resolve/6ab461498e2023f6e3c1baea90a8f0fe38ab64d0/Qwen3.5-0.8B-Q4_K_M.gguf`,
};
/** A phone sold with 8 GB reports a little less. */
export const choose = (memory: number) => (memory > 6_800_000_000 ? LARGE : memory > 3_400_000_000 ? SMALL : null);
const MODEL = Native?.memory ? choose(Native.memory()) : null;
export const sizeOfBrain = MODEL ? (MODEL.bytes / 1e9).toFixed(1) : '';
export const canHaveBrain = !!MODEL;
const path = () => (MODEL && Native?.brainPath(MODEL.name)) || null;

export const canThink = async () => !!(await loadSettings()).brain && !!path();

// ---- the download

export type Growing = { step: 'none' | 'download' | 'check' | 'ready' | 'failed'; part: number; why?: string };
let now: Growing = { step: path() ? 'ready' : 'none', part: 0 };
const listeners = new Set<() => void>();
function set(next: Growing) { now = next; listeners.forEach(tell => tell()); }
export const useBrain = () => useSyncExternalStore(
  tell => { listeners.add(tell); return () => listeners.delete(tell); }, () => now);

// The app was closed before the test ended: it is offered again. If the test itself had crashed the app,
// starting it alone would crash the app each time.
if (path()) loadSettings().then(s => { if (!s.brain && now.step === 'ready') set({ step: 'none', part: 0 }); });

Native?.addListener('brain', e => {
  if (e.step === 'ready') test();
  else if (e.step === 'failed') set({ step: 'failed', part: 0, why: e.why });
  else set({ step: e.step as Growing['step'], part: e.bytes / MODEL!.bytes });
});

export function getBrain() {
  if (!MODEL || now.step === 'download' || now.step === 'check') return;
  if (path()) return test();
  set({ step: 'download', part: 0 });
  Native!.fetchBrain(MODEL.address, MODEL.name, MODEL.bytes, MODEL.sha256);
}

export async function removeBrain() {
  await sleep();
  await Native?.removeBrain();
  await saveSettings({ brain: null });
  set({ step: 'none', part: 0 });
}

/** Every phone is different, so it thinks once about something small, and the time is measured. */
async function test() {
  set({ step: 'check', part: 1 });
  try {
    await wake();
    const began = Date.now();
    const answer = await think({
      system: 'You turn what I say into one word: move, add or remove.', prompt: 'I say now: put the gym one hour later',
      form: 'root ::= "move" | "add" | "remove"',
    });
    if (answer !== 'move') throw new Error('It does not understand.');
    await saveSettings({ brain: Date.now() - began > 12_000 ? 'slow' : 'ready' });
    set({ step: 'ready', part: 1 });
  } catch {
    set({ step: 'failed', part: 1, why: 'The brain doesn’t run on this phone.' });
  }
}

// ---- thinking

const KEEP_AWAKE = 3 * 60_000;
let model: Promise<LlamaContext> | null = null;
let rest: ReturnType<typeof setTimeout> | undefined;
let turn: Promise<unknown> = Promise.resolve();  // one thought at a time

function wake() {
  clearTimeout(rest);
  rest = setTimeout(sleep, KEEP_AWAKE);  // it needs a lot of memory, so it leaves soon after the last word
  return model ??= initLlama({ model: `file://${path()}`, n_ctx: 6144, n_threads: 4, n_gpu_layers: 0 })
    .catch(e => { model = null; throw e; });
}

async function sleep() {
  clearTimeout(rest);
  const old = model;
  model = null;
  await turn.catch(() => {});
  await old?.then(m => m.release()).catch(() => {});
}

/** Talk is open, so the first answer should not wait for the model to load. */
export async function warmBrain() {
  if (!(await canThink())) return;
  const { url, key } = await loadSettings();
  if (url && (await fetchAccount(url, key)).thinks === false) await wake();
}

/** Reads the rules only once: the model keeps the beginning that two thoughts share. */
export function think({ system, prompt, form }: Thought): Promise<string> {
  const mine = turn.catch(() => {}).then(async () => {
    const it = await wake();
    const { text } = await it.completion({
      messages: [{ role: 'system', content: system }, { role: 'user', content: prompt }],
      jinja: true, enable_thinking: false, grammar: form, temperature: 0, n_predict: 700,
    });
    wake().catch(() => {});  // three minutes from now, not from the beginning
    return text.trim();
  });
  turn = mine;
  return mine;
}
