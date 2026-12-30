import { beforeEach, expect, test, vi } from 'vitest';
import type { ChatEvent } from '../src/api';

const spoken: { text: string; onDone: () => void }[] = [];
let events: ChatEvent[] = [];
let url = 'https://x';
let told: (text: string) => void = () => {};

vi.mock('expo-crypto', () => ({ randomUUID: () => `id-${Math.random()}` }));
vi.mock('expo/fetch', () => ({ fetch: vi.fn() }));
vi.mock('expo-speech', () => ({ stop: vi.fn(), speak: (text: string, o: { onDone: () => void }) => { spoken.push({ text, ...o }); } }));
vi.mock('../src/engine', () => ({ Native: null, numberOf: () => 0, speaksNaturally: async () => false }));
vi.mock('../src/settings', () => ({ loadSettings: async () => ({ url, voice: null, rate: 1 }) }));
const thoughts: (string | null)[] = [];
let think = async () => '{"say":"Hi."}';
vi.mock('../src/brain', () => ({ canThink: async () => true, think: () => think() }));
vi.mock('../src/sync', () => ({ syncSurely: async () => {} }));
vi.mock('../src/database', () => ({ blocksOf: async () => [] }));
vi.mock('../src/api', async original => ({
  ...(await original<object>()),
  sendThought: async (_id: string, answer: string | null) => { thoughts.push(answer); },
  chat: async (_id: string, text: string, tell: (e: ChatEvent) => void) => { told(text); events.forEach(tell); },
}));

const { readEvents } = await import('../src/api');
const { ask, lineNow, moves } = await import('../src/assistant');
const { nameVoices, sentences } = await import('../src/voice');
beforeEach(() => { told = () => {}; spoken.length = 0; events = []; url = 'https://x'; });

test('an event that arrives in two pieces is read once', () => {
  const [first, rest] = readEvents('data: {"type":"text","text":"Hi"}\n\ndata: {"type":"te');
  expect(first).toEqual([{ type: 'text', text: 'Hi' }]);
  expect(readEvents(rest + 'xt","text":"!"}\n\n')).toEqual([[{ type: 'text', text: '!' }], '']);
});

test('only complete sentences are spoken early', () => {
  expect(sentences('Done. LeetCode moves to 14:30. And th')).toEqual([['Done.', 'LeetCode moves to 14:30.'], 'And th']);
});

test('the answer is spoken while it is written, and then I can speak again', async () => {
  events = [
    { type: 'text', text: 'Done. All mo' }, { type: 'text', text: 'ved.' },
    { type: 'done', text: 'Done. All moved.', needs_yes: false, changed: true },
  ];
  const again = vi.fn();
  const reply = await ask('I am late', { aloud: true, onSpoken: again });
  expect(reply).toMatchObject({ text: 'Done. All moved.', changed: true, ok: true });
  await vi.waitFor(() => expect(spoken.map(s => s.text)).toEqual(['Done.', 'All moved.']));
  spoken[0].onDone();
  expect(again).not.toHaveBeenCalled();
  spoken[1].onDone();
  expect(again).toHaveBeenCalledOnce();
});

const pushBack = 'LeetCode is skipped. But are you sure? You skipped it yesterday too. How about just 15 minutes now?';

test('after a skip the answer brings buttons', async () => {
  events = [{ type: 'done', text: pushBack, needs_yes: false, changed: true, choices: ['15 minutes now', 'Skip it anyway'] }];
  const spokenAll = vi.fn();
  const reply = await ask('Skip LeetCode', { aloud: true, skip: 'b', onSpoken: spokenAll });
  expect(reply.choices).toEqual(['15 minutes now', 'Skip it anyway']);
  await vi.waitFor(() => expect(spoken).toHaveLength(1));
  spoken[0].onDone();
  expect(spokenAll).toHaveBeenCalledWith(expect.objectContaining({ text: pushBack }));
});

test('a skip without internet stays silent, because it already counts', async () => {
  events = [];
  expect(await ask('Skip LeetCode', { aloud: true, skip: 'b' })).toMatchObject({ ok: false, choices: [] });
  expect(spoken).toEqual([]);
});

test('an answer that comes after I left is not spoken', async () => {
  events = [{ type: 'done', text: pushBack, needs_yes: false, changed: false }];
  await ask('Skip LeetCode', { aloud: true, open: () => false });
  await new Promise(done => setTimeout(done, 5));
  expect(spoken).toEqual([]);
});

test('without a server it says what to do', async () => {
  url = '';
  expect(await ask('Hello')).toMatchObject({ ok: false, text: 'Please sign in first. You find it in Settings.' });
});

test('the lock screen shows only what moved', () => {
  const block = (id: string, start: string, end: string) =>
    ({ id, day: 'd', start, end, title: id, category: 'other', notes: null, status: null });
  expect(moves(
    [block('a', '09:00', '10:00'), block('b', '10:00', '11:00'), block('c', '12:00', '13:00')],
    [block('a', '09:00', '10:00'), block('b', '10:30', '11:30'), block('c', '12:00', '14:00'), block('d', '15:00', '16:00')],
  )).toEqual([
    { title: 'b', before: '10:00', after: '10:30' },
    { title: 'c ends', before: '13:00', after: '14:00' },
    { title: 'd', before: '', after: '15:00' },
  ]);
});

test('voices get readable names, the best first', () => {
  const voice = (identifier: string, language: string, quality: string, name = identifier) => ({ identifier, language, quality, name });
  expect(nameVoices([
    voice('en-us-x-iol-local', 'en-US', 'Default'), voice('en-us-x-tpf-local', 'en-US', 'Enhanced'),
    voice('Daniel-id', 'en-GB', 'Default', 'Daniel'), voice('Anna-id', 'de-DE', 'Default', 'Anna'),
  ] as never).map(v => v.name)).toEqual(['Daniel, British', 'American 1', 'American 2']);
});

test('all cards are answered on the phone, and Claude gets one message', async () => {
  const sent: string[] = [];
  events = [{ type: 'done', text: 'How long? When?', needs_yes: false, changed: false, questions: [
    { question: 'How long will it take?', choices: ['30 minutes', '1 hour'] }, { question: 'When?', choices: ['After dinner', 'Now'] }] }];
  const first = await ask('Add gym', { aloud: true });
  expect(first).toMatchObject({ text: 'How long will it take?', choices: ['30 minutes', '1 hour'] });
  told = text => { sent.push(text); };
  const second = await ask('1 hour', { aloud: true });
  expect(second).toMatchObject({ text: 'When?', choices: ['After dinner', 'Now'], ok: true });
  expect(sent).toEqual([]);
  events = [{ type: 'done', text: 'Gym is at 20:00.', needs_yes: false, changed: false }];
  await ask('After dinner');
  expect(sent).toEqual(['How long will it take? 1 hour. When? After dinner.']);
  await ask('Thanks');
  expect(sent[1]).toBe('Thanks');
});

test('a long answer to a card says it all', async () => {
  const sent: string[] = [];
  events = [{ type: 'done', text: 'x', needs_yes: false, changed: false, questions: [
    { question: 'How long?', choices: ['a', 'b'] }, { question: 'When?', choices: ['c', 'd'] }] }];
  await ask('Add gym');
  told = text => { sent.push(text); };
  events = [{ type: 'done', text: 'Done.', needs_yes: false, changed: false }];
  await ask('one hour tomorrow at six, and drop the break');
  expect(sent).toEqual(['How long? one hour tomorrow at six, and drop the break.']);
});

test('its steps stay under the answer, and it says a short word while it works', async () => {
  events = [{ type: 'working', tool: 'shift_tasks' }, { type: 'done', text: 'Moved.', needs_yes: false, changed: false }];
  await ask('Move all', { aloud: true });
  await vi.waitFor(() => expect(spoken.map(s => s.text)).toEqual(['Okay.', 'Moved.']));
  expect(lineNow()).toMatchObject({ text: 'Moved.', steps: ['Moved tasks'] });
});

test('the phone thinks when the server asks for it, and says so if it can’t', async () => {
  events = [{ type: 'think', system: 's', prompt: 'p', form: 'f' }, { type: 'still' }, { type: 'done', text: 'Hi.', needs_yes: false, changed: false }];
  expect((await ask('hello there')).text).toBe('Hi.');
  think = async () => { throw new Error('no memory'); };
  await ask('hello again');
  await vi.waitFor(() => expect(thoughts).toEqual(['{"say":"Hi."}', null]));
});
