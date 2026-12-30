import { FilterMode, ImageFormat, loadData, MipmapMode, Skia } from '@shopify/react-native-skia';
import { File, Paths } from 'expo-file-system';
import { launchImageLibraryAsync } from 'expo-image-picker';

const LONGEST = 1800;  // a photo of 12 million points would fill the memory

export const ownPhotoUri = (scene: string) => new File(Paths.document, scene.slice('own:'.length)).uri;

/** I pick a photo. A smaller copy of it stays inside the app. Answers its scene, or nothing if I picked none. */
export async function pickPhoto(old?: string): Promise<string | undefined> {
  const picked = await launchImageLibraryAsync({ mediaTypes: ['images'], quality: 1 });
  if (picked.canceled) return;
  const photo = await loadData(picked.assets[0].uri, data => Skia.Image.MakeImageFromEncoded(data));
  if (!photo) throw new Error('This picture can’t be read.');
  const zoom = Math.min(1, LONGEST / Math.max(photo.width(), photo.height()));
  const width = Math.round(photo.width() * zoom), height = Math.round(photo.height() * zoom);
  const surface = Skia.Surface.Make(width, height)!;
  surface.getCanvas().drawImageRectOptions(photo, Skia.XYWHRect(0, 0, photo.width(), photo.height()),
    Skia.XYWHRect(0, 0, width, height), FilterMode.Linear, MipmapMode.Linear, Skia.Paint());
  surface.flush();
  const name = `background-${Date.now()}.jpg`;  // a new name, so the old picture isn't shown from memory
  new File(Paths.document, name).write(surface.makeImageSnapshot().encodeToBytes(ImageFormat.JPEG, 88));
  if (old?.startsWith('own:')) { try { new File(ownPhotoUri(old)).delete(); } catch { /* it is gone already */ } }
  return `own:${name}`;
}
