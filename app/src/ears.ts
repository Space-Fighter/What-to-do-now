import { ExpoSpeechRecognitionModule as Ears, useSpeechRecognitionEvent } from 'expo-speech-recognition';
import { useRef, useState } from 'react';

const language = () => {
  const mine = Intl.DateTimeFormat().resolvedOptions().locale;
  return /^en-[A-Z]{2}$/.test(mine) ? mine : 'en-US';
};

/** Turns speech into text, with the phone's own speech recognition. */
export function useEars(onText: (text: string) => void, onProblem: (words: string) => void) {
  const [hearing, setHearing] = useState(false);
  const [heard, setHeard] = useState('');
  const mine = useRef(false);  // another screen may be listening
  const last = useRef('');

  useSpeechRecognitionEvent('result', e => {
    if (!mine.current) return;
    last.current = e.results[0]?.transcript ?? last.current;
    setHeard(last.current);
  });
  useSpeechRecognitionEvent('error', e => {
    if (!mine.current || last.current) return;
    if (e.error === 'no-speech' || e.error === 'speech-timeout' || e.error === 'aborted') return onProblem('');
    onProblem(e.error === 'network' ? 'Your phone needs internet to understand speech.' : 'I couldn’t listen. You can type instead.');
  });
  useSpeechRecognitionEvent('end', () => {
    if (!mine.current) return;
    mine.current = false;
    setHearing(false);
    setHeard('');
    if (last.current.trim()) onText(last.current.trim());
  });

  async function listen() {
    if (mine.current) return Ears.stop();
    if (!Ears.isRecognitionAvailable()) return onProblem('This phone has no speech recognition. You can type instead.');
    if (!(await Ears.requestPermissionsAsync()).granted) return onProblem('Please allow the microphone in the phone’s settings.');
    mine.current = true;
    last.current = '';
    setHeard('');
    setHearing(true);
    Ears.start({ lang: language(), interimResults: true, continuous: false });
  }

  /** Listens only if I allowed it before, so nobody is asked at a bad moment. */
  async function listenIfAllowed() {
    const allowed = Ears.isRecognitionAvailable() && (await Ears.getPermissionsAsync()).granted;
    if (allowed) await listen();
    return allowed;
  }

  function cancel() {
    if (!mine.current) return;
    mine.current = false;
    setHearing(false);
    Ears.abort();
  }

  return { hearing, heard, listen, listenIfAllowed, cancel };
}
