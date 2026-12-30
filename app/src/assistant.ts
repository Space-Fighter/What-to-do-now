// The conversation with the assistant. Talk and the lock screen share it.
import { randomUUID } from 'expo-crypto';
import { useSyncExternalStore } from 'react';
import { BadKey, chat, fetchChat, Refused, sendThought, type DayPlan, type Question } from './api';
import { canThink, think } from './brain';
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
  questions?: Question[]; answers?: string[];  // cards, and what I answered so far
  plan?: DayPlan[];    // it waits for my yes
  steps?: string[];    // what it did for this answer
  moves?: Move[];      // what looks different now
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

export const lineNow = () => lines.at(-1);

/** The old messages are on the server. */
export async function loadLines() {
  const { url, account } = await loadSettings();
  if (whose !== account) { whose = account; set([]); }  // somebody else has signed in
  if (!url || lines.some(l => l.state)) return;
  const old = await fetchChat();
  if (lines.some(l => l.state)) return;  // I began to talk while they were loading
  set(old.map((m): Line => ({ id: m.id, role: m.role, text: m.text, changed: m.changed, needsYes: m.needs_yes, choices: m.choices, questions: m.questions, plan: m.plan })));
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

const CALENDAR = 'Changed your calendar';
// What I see while it works. ask_me is missing, because the cards show themselves.
const STEPS: Record<string, string> = {
  get_schedule: 'Read your day', get_fixed_times: 'Looked at your fixed times', search_memory: 'Searched my memory',
  get_progress: 'Looked at your progress', set_schedule: 'Drew up a plan', add_tasks: 'Added to your plan', update_block: 'Changed a task',
  delete_block: 'Took a task out', answer_task: 'Marked a task', shift_tasks: 'Moved tasks', swap_tasks: 'Swapped two tasks',
  undo_last_change: 'Took back a change', add_note: 'Made a note', remember_fact: 'Remembered it', add_fixed_times: 'Saved your fixed times',
  save_document: 'Saved your text', forget: 'Forgot it', change_calendar_event: CALENDAR,
};

const LOOKS = new Set(['get_schedule', 'search_memory', 'get_fixed_times', 'get_progress']);

type Options = {
  aloud?: boolean; onSpoken?: (reply: Reply) => void; again?: string;
  skip?: string;           // the task that I skipped. The server argues once
  open?: () => boolean;    // no means: I left, so don't speak anymore
};
export type Reply = { text: string; changed: boolean; needsYes: boolean; choices: string[]; moves: Move[]; plan: DayPlan[]; ok: boolean };
const nothing: Reply = { text: '', changed: false, needsYes: false, choices: [], moves: [], plan: [], ok: false };

/** The cards that wait for my answer now. */
const openCards = () => { const l = lines.at(-1); return l?.questions?.length && !l.state && (l.answers?.length ?? 0) < l.questions.length ? l : null; };

/** Sends a message and follows the answer until its end. `again` repeats a message that didn't arrive. */
export async function ask(text: string, { aloud = false, onSpoken, again, skip, open = () => true }: Options = {}): Promise<Reply> {
  const cards = !again && !skip && openCards();
  if (cards) {
    // The cards are on the phone, so the next one comes at once. Claude gets all my answers in one message.
    const questions = cards.questions!;
    const answers = [...(cards.answers ?? []), text];
    const next = questions[answers.length];
    const alone = text.trim().split(/\s+/).length > 7;  // so many words say more than this one answer
    change(cards.id, { answers: next && !alone ? answers : [...answers, ...questions.slice(answers.length).map(() => '')] });
    if (next && !alone) {
      const reply = { ...nothing, text: next.question, choices: next.choices, ok: true };
      if (aloud) new Speaker(() => onSpoken?.(reply)).end(next.question);
      return reply;
    }
    text = answers.map((a, i) => `${questions[i].question} ${/[.!?]$/.test(a) ? a : `${a}.`}`).join(' ');
  }
  const id = again ?? randomUUID();  // the same id again, so nothing is done twice
  const answerId = `${id}/answer`;
  set([...lines.filter(l => l.id !== id && l.id !== answerId),
    { id, role: 'me', text }, { id: answerId, role: 'assistant', text: '', state: 'writing' }]);

  let written = '';
  let began = false;
  let last = nothing;
  const steps: string[] = [];
  let shown: Partial<Line> = {};
  const speaker = aloud ? new Speaker(() => onSpoken?.(last)) : null;
  const before = await blocksOf(today());

  try {
    if (!(await loadSettings()).url) throw new Refused('Please sign in first. You find it in Settings.');
    await chat(id, text, e => {
      if (e.type === 'still') return;
      if (e.type === 'think') {  // it's my phone's turn. The server waits for its answer
        change(answerId, { steps: ['Thinking on this phone'] });
        think(e).catch(() => null).then(answer => sendThought(id, answer)).catch(() => {});
      } else if (e.type === 'working') {
        if (STEPS[e.tool] && !steps.includes(STEPS[e.tool])) {
          steps.push(STEPS[e.tool]);
          change(answerId, { steps: [...steps] });
        }
        if (written || !STEPS[e.tool]) return;
        if (!began && !skip && open()) speaker?.meanwhile(LOOKS.has(e.tool) ? 'Let me look.' : 'Okay.');
        began = true;
      } else if (e.type === 'text') {
        written += e.text;
        change(answerId, { text: written });
        if (open()) speaker?.add(e.text);
      } else if (e.type === 'restart') {
        written = '';
        speaker?.restart();
      } else {
        const done = e.type === 'done';
        const cards = (done && e.questions) || [];
        const plan = (done && e.plan) || [];
        shown = { questions: cards, plan };
        last = {
          text: cards[0]?.question ?? e.text, changed: done && e.changed, needsYes: done && e.needs_yes,
          choices: cards[0]?.choices ?? ((done && e.choices) || []), moves: [], plan, ok: done,
        };
      }
    }, { skip, canThink: await canThink() });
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
  change(answerId, { text: last.text, state: undefined, changed: last.changed, needsYes: last.needsYes, choices: last.choices, ...shown });
  if (steps.includes(CALENDAR)) await syncSurely().catch(() => {});  // the phone changes the calendar
  else if (last.changed && !skip) {  // the button already started a sync after a skip
    await syncSurely().catch(() => {});  // new times also mean new alarms
    last.moves = moves(before, await blocksOf(today()));
    change(answerId, { moves: last.moves });
  }
  return last;
}
