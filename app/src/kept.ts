// The photos that DayGoof has read. They stay on this phone. Only the text goes to my account.
import { Directory, File, Paths } from 'expo-file-system';

const NAME = /^kept-(\d+)\.jpg$/;
export type Kept = { uri: string; at: number };

export function keptPhotos(): Kept[] {
  return new Directory(Paths.document).list()
    .flatMap(f => { const found = f instanceof File && NAME.exec(f.name); return found ? [{ uri: f.uri, at: Number(found[1]) }] : []; })
    .sort((a, b) => b.at - a.at);
}

export function keepPhoto(uri: string) {
  new File(uri).copy(new File(Paths.document, `kept-${Date.now()}.jpg`));
}

export const removePhoto = (uri: string) => { try { new File(uri).delete(); } catch { /* it is gone already */ } };
export const forgetPhotos = () => keptPhotos().forEach(p => removePhoto(p.uri));
