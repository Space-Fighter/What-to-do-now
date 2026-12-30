import { ExpoSpeechRecognitionModule as Phone } from 'expo-speech-recognition';
import { blocksOf, upcoming } from './database';
import { hearsWell, mayListen, Native } from './engine';
import { today } from './time';
import { names } from './turns';

export type EarEvent = 'began' | 'words' | 'heard' | 'nothing' | 'closed' | 'problem';
type Tell = (event: EarEvent, text: string) => void;
export type Ears = {
  handsFree: boolean;  // stays open while DayGoof speaks, so I can interrupt
  start: () => void;
  stop: () => void;
};

const language = () => {
  const mine = Intl.DateTimeFormat().resolvedOptions().locale;
  return /^en-[A-Z]{2}$/.test(mine) ? mine : 'en-US';
};

/** The good ears if the phone has them, else the phone's own speech recognition. */
export async function openEars(tell: Tell, askMe: boolean): Promise<{ ears: Ears | null; problem: string }> {
  const no = { ears: null, problem: 'Please allow the microphone in the phone’s settings.' };
  if (await hearsWell()) return (await mayListen(askMe)) ? { ears: await ownEars(tell), problem: '' } : no;
  if (!Phone.isRecognitionAvailable()) return { ears: null, problem: 'This phone has no speech recognition. You can type instead.' };
  const { granted } = await (askMe ? Phone.requestPermissionsAsync() : Phone.getPermissionsAsync());
  return granted ? { ears: await phoneEars(tell), problem: '' } : no;
}

async function ownEars(tell: Tell): Promise<Ears> {
  const line = Native!.addListener('ears', e => tell(e.event as EarEvent, e.text));
  await Native!.listen(names(await upcoming().catch(() => [])));
  return { handsFree: true, start: () => {}, stop: () => { line.remove(); Native!.stopListening().catch(() => {}); } };
}

/** These ears hear one sentence and close. The conversation opens them again. */
async function phoneEars(tell: Tell): Promise<Ears> {
  const titles = (await blocksOf(today()).catch(() => [])).map(b => b.title);
  let open = false;
  let last = '';
  let broken = '';
  const lines = [
    Phone.addListener('result', e => { if (open) { last = e.results[0]?.transcript ?? last; tell('words', last); } }),
    Phone.addListener('speechstart', () => { if (open) tell('began', ''); }),
    Phone.addListener('error', e => {
      if (/^(no-speech|speech-timeout|aborted)$/.test(e.error)) return;
      broken = e.error === 'network' ? 'Your phone needs internet to understand speech.' : 'I couldn’t listen. You can type instead.';
    }),
    Phone.addListener('end', () => {
      if (!open) return;
      open = false;
      if (last.trim()) tell('heard', last.trim());
      else if (broken) tell('problem', broken);
      else tell('nothing', '');
    }),
  ];
  return {
    handsFree: false,
    start: () => {
      if (open) return;
      open = true;
      last = broken = '';
      // My task names help it to write "LeetCode" and not "leaked code".
      Phone.start({ lang: language(), interimResults: true, continuous: false, contextualStrings: [...new Set(titles)].slice(0, 50) });
    },
    stop: () => { if (open) { open = false; Phone.abort(); } },
  };
}
