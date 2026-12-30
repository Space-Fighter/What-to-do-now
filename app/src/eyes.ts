// Reads the words in a photo on the phone itself: free, offline, and nobody else sees it. See modules/daygoof-eyes.
import { requireOptionalNativeModule } from 'expo';
import type { Word } from './timetable';

const Native = requireOptionalNativeModule<{ read(uri: string): Promise<Word[]> }>('DayGoofEyes');
export async function readPhoto(uri: string): Promise<Word[]> {
  if (!Native) throw new Error('This phone can’t read photos.');
  return Native.read(uri);
}
