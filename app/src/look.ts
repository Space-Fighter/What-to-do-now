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
};

export const accent = controls.accent;
export const onAccent = '#04150e';

/** Which mode, which colours, which photo. Screens over the lock screen are always dark. */
export function useLook(always?: Mode) {
  const settings = useSettings();
  const phone = useColorScheme();
  const theme = settings.theme ?? controls.theme;
  const mode: Mode = theme === 'dark' || (theme === 'system' && phone === 'dark') ? 'dark' : 'light';
  const chosen = settings.scene[mode] ?? controls[mode].scene;
  const scene = chosen in PHOTOS ? chosen : controls[mode].scene;
  const colors: Colors = controls[always ?? mode];
  return { mode: always ?? mode, theme, colors, scene };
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
