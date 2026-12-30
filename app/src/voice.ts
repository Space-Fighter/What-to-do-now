import * as Speech from 'expo-speech';
import { useEffect, useState } from 'react';
import { Native, numberOf, speaksNaturally } from './engine';
import { loadSettings } from './settings';
import { spokenForm } from './turns';

const LANDS: Record<string, string> = {
  US: 'American', GB: 'British', IN: 'Indian', AU: 'Australian', IE: 'Irish', ZA: 'South African',
  CA: 'Canadian', NZ: 'New Zealand', NG: 'Nigerian', KE: 'Kenyan', SG: 'Singaporean', PH: 'Philippine',
};

export type NamedVoice = { id: string; name: string };

/** Best quality first inside each country. Android calls its voices "en-in-x-ene-local", so they get readable names. */
export function nameVoices(voices: Speech.Voice[]): NamedVoice[] {
  const count: Record<string, number> = {};
  return voices
    .filter(v => /^en\b/i.test(v.language))
    .map(v => ({ v, land: (v.language.split(/[-_]/)[1] ?? '').toUpperCase() }))
    .sort((a, b) => a.land.localeCompare(b.land)
      || Number(b.v.quality === 'Enhanced') - Number(a.v.quality === 'Enhanced')
      || a.v.identifier.localeCompare(b.v.identifier))
    .map(({ v, land }) => {
      const country = LANDS[land] ?? (land || 'English');
      count[country] = (count[country] ?? 0) + 1;
      const own = /^[A-Z][a-z]+( \(.*\))?$/.test(v.name);
      return { id: v.identifier, name: own ? `${v.name}, ${country}` : `${country} ${count[country]}` };
    });
}

/** The voice list. Android's voice engine needs a moment after the app starts, so we ask again. */
export function useVoices(): NamedVoice[] {
  const [list, setList] = useState<NamedVoice[]>([]);
  useEffect(() => {
    let tries = 0;
    let timer: ReturnType<typeof setTimeout>;
    const load = async () => {
      const found = nameVoices(await Speech.getAvailableVoicesAsync().catch(() => []));
      setList(found);
      if (found.length === 0 && ++tries < 8) timer = setTimeout(load, 700);
    };
    load();
    return () => clearTimeout(timer);
  }, []);
  return list;
}

// ---- what is spoken now

const ECHO_LASTS = 400;
const waiting = new Map<string, () => void>();  // the sentences that aren't finished
let lately = '';   // what was spoken in this answer
let silentSince = 0;
let number = 0;
let round = 0;     // "hush" starts a new one
const listeners = new Set<(on: boolean) => void>();
export const onSpeaking = (tell: (on: boolean) => void) => { listeners.add(tell); return () => { listeners.delete(tell); }; };

export const isSpeaking = () => waiting.size > 0;
/** Can the microphone hear the loudspeaker now? */
export const isLoud = () => isSpeaking() || Date.now() - silentSince < ECHO_LASTS;
/** The words that it may hear then. */
export const spokenLately = () => lately;

function finished(id: string) {
  const done = waiting.get(id);
  if (!done) return;
  waiting.delete(id);
  if (!waiting.size) { silentSince = Date.now(); listeners.forEach(tell => tell(false)); }
  done();
}
Native?.addListener('said', e => finished(e.id));

/** Says one sentence. Several calls wait for each other. */
export async function say(text: string, done: () => void = () => {}, only?: string) {
  const mine = round;
  const { voice, rate } = await loadSettings();
  const chosen = only ?? voice;
  const natural = await speaksNaturally(chosen);
  const words = spokenForm(text);
  if (mine !== round || !words) return done();
  const id = `s${++number}`;
  if (!isLoud()) lately = '';
  lately = `${lately} ${words}`.slice(-1_500);
  waiting.set(id, done);
  listeners.forEach(tell => tell(true));
  if (natural) return Native!.speak(id, words, numberOf(chosen), rate);
  const own = chosen?.startsWith('natural:') ? null : chosen;
  const end = () => finished(id);
  Speech.speak(words, { voice: own ?? undefined, language: own ? undefined : 'en-US', rate, onDone: end, onStopped: end, onError: end });
}

export function hush() {
  round++;
  Native?.hush();
  Speech.stop();
  [...waiting.keys()].forEach(finished);
}

/** Quieter while I may be interrupting. */
export const duck = (on: boolean) => { Native?.duck(on); };

/** Cuts off the sentences that are complete. The rest waits for more words. */
export function sentences(text: string): [ready: string[], rest: string] {
  const parts = text.split(/(?<=[.!?])\s+/);
  const rest = parts.pop() ?? '';
  return [parts.filter(Boolean), rest];
}

/** Speaks an answer while it is still being written, one sentence at a time. */
export class Speaker {
  private rest = '';
  private open = 0;
  private ended = false;
  private closed = false;
  spoke = false;
  constructor(private whenDone: () => void = () => {}) {}

  add(piece: string) {
    const [ready, rest] = sentences(this.rest + piece);
    this.rest = rest;
    ready.forEach(s => this.speak(s));
  }

  /** The assistant began its answer again. */
  restart() {
    this.rest = '';
    hush();
  }

  /** A short word while Claude still thinks. It doesn't count as the answer. */
  meanwhile(word: string) {
    if (this.spoke || this.closed) return;
    this.open++;
    say(word, () => { this.open--; this.check(); });
  }

  end(whole: string) {
    if (!this.spoke) this.rest = whole;
    if (this.rest.trim()) this.speak(this.rest);
    this.rest = '';
    this.ended = true;
    this.check();
  }

  stop() {
    this.closed = true;
    hush();
  }

  private speak(sentence: string) {
    if (this.closed) return;
    this.spoke = true;
    this.open++;
    say(sentence, () => { this.open--; this.check(); });
  }

  private check() {
    if (this.ended && this.open === 0 && !this.closed) {
      this.closed = true;
      this.whenDone();
    }
  }
}
