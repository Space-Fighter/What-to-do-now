import { afterEach, beforeEach, expect, test, vi } from 'vitest';

vi.mock('expo-keep-awake', () => ({ activateKeepAwakeAsync: vi.fn(), deactivateKeepAwake: vi.fn() }));
vi.mock('../src/ears', () => ({ openEars: vi.fn() }));
vi.mock('../src/wake', () => ({ listenAgain: vi.fn(), pauseWake: vi.fn() }));
vi.mock('../src/voice', () => ({}));
vi.mock('react', () => ({}));

const { Conversation } = await import('../src/conversation');
const { isEcho, isFiller, isGoodbye, names, spokenForm, unfinished, unloop } = await import('../src/turns');

let sent: string[]; let turns: { open: () => boolean; onSpoken: () => void }[]; let answers: (() => void)[];
let ended: string[]; let seen: string[]; let speaking: boolean; let lately: string;
const mouth = { hush: vi.fn(() => { speaking = false; }), duck: vi.fn(), isSpeaking: () => speaking, isLoud: () => speaking, spokenLately: () => lately };

function begin(handsFree = true) {
  const ears = { handsFree, start: vi.fn(), stop: vi.fn() };
  const talk = new Conversation({
    mouth, patience: () => 10_000, show: phase => { if (seen.at(-1) !== phase) seen.push(phase); }, ended: why => { ended.push(why); },
    send: (text, turn) => { sent.push(text); turns.push(turn); return new Promise<void>(done => answers.push(done)); },
  });
  talk.start(ears);
  return { talk, ears };
}
const say = (talk: InstanceType<typeof Conversation>, text: string) => { talk.hear('began'); talk.hear('heard', text); };
/** Claude's answer arrives and is spoken until its end. */
async function answer(n = answers.length - 1) { answers[n](); await vi.advanceTimersByTimeAsync(0); turns[n].onSpoken(); }

beforeEach(() => { vi.useFakeTimers(); sent = []; turns = []; answers = []; ended = []; seen = []; speaking = false; lately = ''; mouth.hush.mockClear(); });
afterEach(() => { vi.useRealTimers(); });

test('one tap is enough: it listens again after every answer', async () => {
  const { talk } = begin();
  say(talk, 'What is next?');
  await answer();
  say(talk, 'Skip it.');
  expect(sent).toEqual(['What is next?', 'Skip it.']);
  expect(seen).toEqual(['listening', 'thinking', 'listening', 'thinking']);
});

test('a half sentence waits for its other half', async () => {
  const { talk } = begin();
  say(talk, 'Move LeetCode to');
  await vi.advanceTimersByTimeAsync(800);
  expect(sent).toEqual([]);
  say(talk, 'four thirty.');
  expect(sent).toEqual(['Move LeetCode to four thirty.']);
});

test('a half sentence is sent if nothing follows', async () => {
  const { talk } = begin();
  say(talk, 'Move LeetCode and');
  await vi.advanceTimersByTimeAsync(1_300);
  expect(sent).toEqual(['Move LeetCode and']);
});

test('I can interrupt the voice, and the rest of the old answer stays silent', async () => {
  const { talk } = begin();
  say(talk, 'Plan my evening.');
  answers[0]();
  await vi.advanceTimersByTimeAsync(0);
  speaking = true; lately = 'Gym at 6 PM. Then dinner.';
  talk.hear('began');
  expect(mouth.duck).toHaveBeenLastCalledWith(true);
  expect(turns[0].open()).toBe(true);
  talk.hear('words', 'no I am too tired');
  expect(mouth.hush).toHaveBeenCalled();
  expect(turns[0].open()).toBe(false);
  talk.hear('heard', 'No, I am too tired for that.');
  expect(sent).toEqual(['Plan my evening.', 'No, I am too tired for that.']);
});

test('its own voice from the loudspeaker is not me', async () => {
  const { talk } = begin();
  say(talk, 'Plan my evening.');
  answers[0]();
  await vi.advanceTimersByTimeAsync(0);
  mouth.hush.mockClear();
  speaking = true; lately = 'Gym at 6 PM. Then dinner.';
  say(talk, 'Jim at 6 p.m. then dinner');
  expect(sent).toHaveLength(1);
  expect(mouth.hush).not.toHaveBeenCalled();
  expect(turns[0].open()).toBe(true);
});

test('repeating its words after it is silent counts', async () => {
  const { talk } = begin();
  say(talk, 'Move it.');
  await answer();
  lately = 'To 4 PM or 5 PM?';
  say(talk, '5 PM.');
  expect(sent.at(-1)).toBe('5 PM.');
});

test('what I add while Claude still works is sent next, one after the other', async () => {
  const { talk } = begin();
  say(talk, 'Add gym at six.');
  say(talk, 'And call mum.');
  expect(sent).toHaveLength(1);
  expect(turns[0].open()).toBe(false);
  await answer(0);
  expect(sent).toEqual(['Add gym at six.', 'And call mum.']);
});

test('it ends when I say so, or when I say nothing', async () => {
  const one = begin();
  say(one.talk, 'Okay, that’s all, thanks.');
  const two = begin();
  await vi.advanceTimersByTimeAsync(10_000);
  expect(ended).toEqual(['goodbye', 'silence']);
  expect(sent).toEqual([]);
  expect(two.ears.stop).toHaveBeenCalled();
});

test('ears that hear only one sentence are opened again', async () => {
  const { talk, ears } = begin(false);
  expect(ears.start).toHaveBeenCalledTimes(1);
  talk.hear('nothing');
  expect(ears.start).toHaveBeenCalledTimes(2);
  say(talk, 'What is next?');
  await answer();
  expect(ears.start).toHaveBeenCalledTimes(3);
});

test('small decisions about words', () => {
  expect(['Move it to', 'Gym, dinner, and', 'I want...', 'Tomorrow,'].map(unfinished)).toEqual([true, true, true, true]);
  expect(['Move it to four.', 'What is it for?', 'Yes.', 'Skip it'].map(unfinished)).toEqual([false, false, false, false]);
  expect(isFiller('Hmm.') && isFiller('Uh, um') && !isFiller('No')).toBe(true);
  expect(isGoodbye('Bye bye!') && isGoodbye('No, that’s it') && !isGoodbye('No') && !isGoodbye('That’s all wrong')).toBe(true);
  expect(isEcho('2:30 p.m.', 'It is at 2:30 PM.')).toBe(true);
});

test('times and signs are spoken as a person says them', () => {
  expect(spokenForm('**LeetCode** 14:30–15:00.')).toBe('LeetCode 2:30 PM to 3 PM.');
  expect(spokenForm('It’s 09:05. - Gym at 00:00')).toBe('It’s 9:05 AM. - Gym at 12 AM');
  expect(spokenForm('- Gym at 6:00 PM ✅')).toBe('Gym at 6:00 PM');
});

test('a model that got stuck says each thing once', () => {
  expect(unloop('Move gym to 7 move gym to 7 move gym to 7 move')).toBe('Move gym to 7');
  expect(unloop('Move gym to 7 and drop drop drop drop drop')).toBe('Move gym to 7 and drop');
  for (const mine of ['No, no, no, don’t do that', 'Move gym to seven and gym clothes to eight', 'Very, very good', ''])
    expect(unloop(mine)).toBe(mine);
});

test('the ears are told the names in my plan', () => {
  expect(names([{ title: 'LeetCode' }, { title: 'Gym and DBMS revision' }, { title: 'Gym' }, { title: 'जिम 🏋️ C++ 7' }]))
    .toBe('LeetCode/Gym/gym/DBMS/revision');
  expect(names([])).toBe('');
});
