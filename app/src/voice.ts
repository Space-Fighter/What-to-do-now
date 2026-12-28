import * as Speech from 'expo-speech';
import { loadSettings } from './settings';

export async function englishVoices() {
  const voices = await Speech.getAvailableVoicesAsync();
  return voices
    .filter(v => v.language.startsWith('en'))
    .sort((a, b) => Number(b.quality === 'Enhanced')
                  - Number(a.quality === 'Enhanced'));
}

export async function say(text: string) {
  const { voice, rate } = await loadSettings();
  const [best] = await englishVoices();
  Speech.speak(text, {
    voice: voice ?? best?.identifier,
    rate,
  });
}
