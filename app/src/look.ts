import type { TextStyle, ViewStyle } from 'react-native';
import { useColorScheme } from 'react-native';
import controls from '../frontend-controls.json';
import { useSettings, type Mode } from './settings';

export { controls };
export type GlassKind = keyof typeof controls.liquidGlass;
export type Colors = typeof controls.dark;

export const PHOTOS: Record<string, number> = {
  desert: require('../assets/scenes/desert.jpg'),
  alps: require('../assets/scenes/alps.jpg'),
  forest: require('../assets/scenes/forest.jpg'),
  tunnel: require('../assets/scenes/tunnel.jpg'),
  pass: require('../assets/scenes/pass.jpg'),
  dawn: require('../assets/scenes/dawn.jpg'),
  sea: require('../assets/scenes/sea.jpg'),
  dunes: require('../assets/scenes/dunes.jpg'),
  mist: require('../assets/scenes/mist.jpg'),
  aurora: require('../assets/scenes/aurora.jpg'),
  night: require('../assets/scenes/night.jpg'),
  waves: require('../assets/scenes/waves.jpg'),
  bloom: require('../assets/scenes/bloom.jpg'),
};

export const accent = controls.accent;
export const onAccent = '#04150e';

/** A scene is the name of a picture, "solid:#123a4a", or "own:" with the file of my photo. */
export const sceneName = (scene: string) =>
  scene.startsWith('own:') ? 'My photo'
    : scene.startsWith('solid:') ? [...controls.solids.dark, ...controls.solids.light].find(s => `solid:${s.color}` === scene)?.name ?? 'One colour'
    : controls.scenes.find(s => s.id === scene)?.name ?? '';

/** Which mode, which colours, which photo. Screens over the lock screen are always dark. */
export function useLook(always?: Mode) {
  const settings = useSettings();
  const phone = useColorScheme();
  const theme = settings.theme ?? controls.theme;
  const mode: Mode = theme === 'dark' || (theme === 'system' && phone === 'dark') ? 'dark' : 'light';
  const shown = always ?? mode;
  const chosen = settings.scene[shown] ?? controls[shown].scene;
  const known = chosen in PHOTOS || chosen.startsWith('solid:') || chosen.startsWith('own:');
  const scene = known ? chosen : controls[shown].scene;
  const colors: Colors = controls[shown];
  return { mode: shown, theme, colors, scene };
}

/** Black or white, whatever is easier to read on this colour. */
export function inkOn(color: string) {
  const [r, g, b] = [1, 3, 5].map(i => parseInt(color.slice(i, i + 2), 16));
  return 0.299 * r + 0.587 * g + 0.114 * b > 150 ? '#111511' : '#ffffff';
}

/** The boxes in Talk have a look of their own: solid like the theme, in one colour, or glass. */
export function useChatLook() {
  const { colors, mode } = useLook();
  const { chatBox } = useSettings();
  if (chatBox === 'glass') return { colors, glass: true };
  const back = chatBox.startsWith('#') ? chatBox : controls.chat[mode];
  const dark = inkOn(back) === '#ffffff';
  const own = controls[dark ? 'dark' : 'light'];
  const chat: Colors = { ...colors, bar: back, text: own.text, soft: own.soft, line: own.line, rim: own.line,
    row: dark ? 'rgba(255,255,255,0.07)' : 'rgba(17,21,17,0.05)' };
  return { colors: chat, glass: false };
}

/** Poppins has one file for each weight. */
export const font = {
  normal: 'Poppins_400Regular', medium: 'Poppins_500Medium',
  strong: 'Poppins_600SemiBold', bold: 'Poppins_700Bold',
};

/** Keeps text readable on a photo. */
export const halo = (mode: Mode): TextStyle => ({
  textShadowColor: mode === 'dark' ? 'rgba(0,0,0,0.5)' : 'rgba(255,255,255,0.85)',
  textShadowRadius: mode === 'dark' ? 10 : 16,
});

/** The parts of the glass that don't bend light: tint, bright upper edge, rim and shadow. */
export const glassSurface = (c: Colors, radius: number): ViewStyle => ({
  borderRadius: radius, borderWidth: 1, borderColor: c.rim,
  experimental_backgroundImage: `linear-gradient(180deg, ${c.tintTop}, ${c.tintBottom})`,
  boxShadow: `0px 14px 34px ${c.shadow}, inset 0px 1px 1px ${c.highlight}, inset 0px 0px 0px 1px ${c.rim}`,
});
