// A conversation: I tap the microphone once and just talk. It listens, answers, and listens again.
import { activateKeepAwakeAsync, deactivateKeepAwake } from 'expo-keep-awake';
import { useEffect, useRef, useState } from 'react';
import { openEars, type Ears, type EarEvent } from './ears';
import { isEcho, isFiller, isGoodbye, unfinished, unloop } from './turns';
import * as voice from './voice';
import { listenAgain, pauseWake } from './wake';

export type Phase = 'off' | 'listening' | 'thinking' | 'speaking' | 'resting';  // resting: no microphone, only buttons
export type End = 'silence' | 'goodbye' | 'closed' | 'me' | 'problem';
export type Turn = { open: () => boolean; onSpoken: () => void };
type Mouth = Pick<typeof voice, 'hush' | 'duck' | 'isSpeaking' | 'isLoud' | 'spokenLately'>;

type Options = {
  send: (text: string, turn: Turn) => Promise<unknown>;
  show: (phase: Phase, words: string) => void;
  ended: (why: End, words: string) => void;
  patience: () => number;  // how long it waits for me, in milliseconds
  mouth?: Mouth;
};
const THINK_ON = 1_300;  // extra time after "move it to…"

export class Conversation {
  private phase: Phase = 'off';
  private ears: Ears | null = null;
  private round = 0;      // which message this is, so an older answer isn't spoken
  private sending = false;
  private waiting = '';   // the beginning of a sentence that I haven't finished
  private over = false;   // I began while DayGoof was speaking, so it may be its echo
  private next = '';      // what I said while Claude was still working
  private think?: ReturnType<typeof setTimeout>;
  private bored?: ReturnType<typeof setTimeout>;
  private mouth: Mouth;
  constructor(private use: Options) { this.mouth = use.mouth ?? voice; }

  get on() { return this.phase !== 'off'; }

  /** `opening` is sent first, as if I had said it. */
  start(ears: Ears | null, opening?: string) {
    this.ears = ears;
    this.show('listening');
    if (opening) this.say(opening);
    else this.listen();
  }

  /** The microphone is ready later than the first message. */
  attach(ears: Ears) {
    if (!this.on) return ears.stop();
    this.ears = ears;
    if (this.phase === 'resting') this.listen();
  }

  end(why: End, words = '') {
    if (!this.on) return;
    this.round++;
    clearTimeout(this.think);
    clearTimeout(this.bored);
    this.ears?.stop();
    this.ears = null;
    this.mouth.hush();
    this.waiting = this.next = '';
    this.show('off');
    this.use.ended(why, words);
  }

  /** I tapped or typed instead of speaking. */
  say(text: string) {
    this.interrupt();
    if (this.sending) this.next = text;
    else this.send(text);
  }

  /** The voice begins, or it is silent. After a short "Okay" it may still be thinking. */
  speaking(on: boolean) {
    if (on && this.phase === 'thinking') this.show('speaking');
    if (!on && this.phase === 'speaking' && this.sending) this.show('thinking');
  }

  hear(event: EarEvent, text = '') {
    if (!this.on) return;
    const over = this.mouth.isSpeaking();
    const echo = this.over && isEcho(text, this.mouth.spokenLately());
    if (event === 'closed') return this.end('closed');
    if (event === 'problem') return this.end('problem', text);
    if (event === 'began') {
      clearTimeout(this.think);
      clearTimeout(this.bored);
      this.over = this.mouth.isLoud();
      if (over) this.mouth.duck(true);
      return;
    }
    if (event === 'words') {
      if (echo || (over && text.split(' ').length < 2)) return;
      if (over) this.interrupt();
      return this.show(this.sending ? 'thinking' : 'listening', join(this.waiting, text));
    }
    this.mouth.duck(false);
    if (event === 'nothing' || echo || isFiller(text)) return this.goOn();
    this.interrupt();
    const whole = join(this.waiting, text);
    if (isGoodbye(whole)) return this.end('goodbye');
    if (this.sending) { this.next = join(this.next, text); return; }
    this.waiting = whole;
    this.show('listening', whole);
    if (unfinished(whole)) this.goOn();
    else this.send(whole);
  }

  /** Nothing new was said. A half sentence is sent after a moment. */
  private goOn() {
    if (this.sending || this.mouth.isSpeaking()) return;
    this.show('listening', this.waiting);
    if (this.waiting) {
      clearTimeout(this.think);
      this.think = setTimeout(() => this.send(this.waiting), THINK_ON);
    }
    this.wait();
    if (!this.ears?.handsFree) this.ears?.start();
  }

  private interrupt() {
    this.round++;
    clearTimeout(this.think);
    clearTimeout(this.bored);
    this.mouth.hush();
  }

  private listen() {
    if (!this.on) return;
    this.show(this.ears ? 'listening' : 'resting');
    this.wait();
    if (!this.ears?.handsFree) this.ears?.start();
  }

  private wait() {
    clearTimeout(this.bored);
    this.bored = setTimeout(() => this.end('silence'), this.use.patience());
  }

  private async send(text: string) {
    const mine = ++this.round;
    clearTimeout(this.bored);
    this.waiting = '';
    this.sending = true;
    if (!this.ears?.handsFree) this.ears?.stop();
    this.show('thinking', text);
    const current = () => this.on && mine === this.round;
    try {
      await this.use.send(text, { open: current, onSpoken: () => { if (current()) this.listen(); } });
    } catch {
      if (current()) this.listen();
    }
    this.sending = false;
    if (!this.on) return;
    if (this.next) {
      const more = this.next;
      this.next = '';
      this.send(more);
    } else if (!current()) this.listen();  // I interrupted, and then said nothing useful
  }

  private show(phase: Phase, words = '') {
    this.phase = phase;
    this.use.show(phase, words);
  }
}

const join = (a: string, b: string) => (a ? `${a.replace(/[.…,-]+\s*$/, '')} ${b}` : b);

/** One conversation for a screen. It ends when the screen closes. */
export function useConversation(use: Omit<Options, 'show' | 'mouth'>) {
  const [state, setState] = useState<{ phase: Phase; words: string }>({ phase: 'off', words: '' });
  const newest = useRef(use);
  newest.current = use;
  const talk = useRef<Conversation>(undefined);
  const keep = useRef<ReturnType<typeof setInterval>>(undefined);
  talk.current ??= new Conversation({
    show: (phase, words) => setState({ phase, words }),
    send: (text, turn) => newest.current.send(text, turn),
    patience: () => newest.current.patience(),
    ended: (why, words) => {
      clearInterval(keep.current);
      deactivateKeepAwake('talk').catch(() => {});
      listenAgain().catch(() => {});
      newest.current.ended(why, words);
    },
  });

  useEffect(() => {
    const off = voice.onSpeaking(on => talk.current!.speaking(on));
    return () => { off(); talk.current!.end('me'); };
  }, []);

  /** `askMe`: may the phone ask me for the microphone now? */
  async function start({ askMe = true, opening }: { askMe?: boolean; opening?: string } = {}) {
    if (talk.current!.on) return;
    voice.hush();
    // "Okay DayGoof" and a conversation can't use the microphone at the same time.
    await pauseWake().catch(() => {});
    clearInterval(keep.current);
    keep.current = setInterval(() => { pauseWake().catch(() => {}); }, 45_000);
    activateKeepAwakeAsync('talk').catch(() => {});
    if (opening) talk.current!.start(null, opening);
    const { ears, problem } = await openEars((event, text) => talk.current!.hear(event, unloop(text)), askMe);
    if (opening) { if (ears) talk.current!.attach(ears); return; }
    talk.current!.start(ears);
    if (!ears) talk.current!.end('problem', problem);
  }

  return { ...state, start, stop: () => talk.current!.end('me'), say: (text: string) => talk.current!.say(text) };
}
