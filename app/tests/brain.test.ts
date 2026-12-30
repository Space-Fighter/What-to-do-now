import { expect, test, vi } from 'vitest';

const asked: { grammar: string }[] = [];
let saved: object = {}, loads = 0;
let grown: (e: { bytes: number; step: string; why?: string }) => void = () => {};
let file: string | null = null;
vi.mock('llama.rn', () => ({ initLlama: async () => { loads++; return { completion: async (p: { grammar: string }) => { asked.push(p); return { text: ' move ' }; }, release: async () => {} }; } }));
vi.mock('../src/api', () => ({ fetchAccount: async () => ({ thinks: false }) }));
vi.mock('../src/settings', () => ({ loadSettings: async () => ({ brain: null, url: 'x', key: 'k', ...saved }), saveSettings: async (s: object) => { saved = { ...saved, ...s }; } }));
vi.mock('../src/engine', () => ({ Native: {
  memory: () => 7_600_000_000, brainPath: () => file, removeBrain: async () => { file = null; },
  fetchBrain: () => { file = '/brain/x.gguf'; grown({ bytes: 0, step: 'ready' }); },
  addListener: (_: string, tell: typeof grown) => { grown = tell; },
} }));
const { canThink, choose, getBrain, removeBrain, think } = await import('../src/brain');

test('each phone gets a model that fits into its memory', () => {
  expect(choose(11_500_000_000)?.name).toContain('gemma');
  expect(choose(5_600_000_000)?.name).toContain('qwen');
  expect(choose(2_800_000_000)).toBe(null);
});

test('it is loaded, tested once, and then thinks', async () => {
  expect(await canThink()).toBe(false);
  getBrain();
  await vi.waitFor(async () => expect(await canThink()).toBe(true));
  expect(saved).toEqual({ brain: 'ready' });
  expect(await think({ system: 's', prompt: 'p', form: 'root ::= "x"' })).toBe('move');
  expect(asked.at(-1)?.grammar).toBe('root ::= "x"');
  expect(loads).toBe(1);  // it stays awake between two thoughts
  await removeBrain();
  expect(await canThink()).toBe(false);
});
