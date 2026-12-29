import Svg, { Circle, Path, Rect } from 'react-native-svg';

const mic = <><Rect x={9} y={3} width={6} height={11} rx={3} /><Path d="M5 11a7 7 0 0 0 14 0M12 18v3" /></>;

const DRAWINGS = {
  clock: <><Circle cx={12} cy={12} r={9} /><Path d="M12 7v5l3 2" /></>,
  mic,
  bars: <Path d="M4 20V10M10 20V4M16 20v-7M22 20H2" />,
  gear: <><Circle cx={12} cy={12} r={3} /><Path d="M12 2v3M12 19v3M2 12h3M19 12h3M5 5l2 2M17 17l2 2M19 5l-2 2M7 17l-2 2" /></>,
  check: <Path d="m5 13 4 4L19 7" />,
  bell: <Path d="M6 9a6 6 0 0 1 12 0c0 6 2 7 2 8H4c0-1 2-2 2-8M10 21h4" />,
  moon: <Path d="M20 14A8 8 0 1 1 10 4a7 7 0 0 0 10 10z" />,
  server: <><Rect x={3} y={4} width={18} height={7} rx={2} /><Rect x={3} y={13} width={18} height={7} rx={2} /><Path d="M7 7.500h.01M7 16.500h.01" /></>,
  down: <Path d="m6 9 6 6 6-6" />,
  alarm: <><Circle cx={12} cy={13} r={7} /><Path d="M12 9v4l2 2M4 5l3-2M20 5l-3-2" /></>,
  up: <Path d="M12 19V5M6 11l6-6 6 6" />,
  flame: <Path d="M12 3c1 4 6 6 6 11a6 6 0 0 1-12 0c0-2 1-3 2-4 0 2 1 3 2 3 1-3-1-6 2-10z" />,
  done: <><Circle cx={12} cy={12} r={9} /><Path d="m8 12 3 3 5-6" /></>,
  lock: <><Rect x={5} y={11} width={14} height={10} rx={2} /><Path d="M8 11V7a4 4 0 0 1 8 0v4" /></>,
  book: <Path d="M5 4h11a3 3 0 0 1 3 3v13H8a3 3 0 0 1-3-3zM5 17a3 3 0 0 1 3-3h11M9 8h6" />,
  warning: <Path d="M12 4 2.500 20h19zM12 10v4M12 17h.01" />,
  bin: <Path d="M4 7h16M9 7V4h6v3M6 7l1 13h10l1-13M10 11v5M14 11v5" />,
  play: <Path d="M7 4v16l13-8z" />,
  back: <Path d="M19 12H5M11 6l-6 6 6 6" />,
  cloud: <Path d="M7 19a5 5 0 0 1-.500-9.970A6.500 6.500 0 0 1 19 11.500 3.800 3.800 0 0 1 18.200 19z" />,
  globe: <><Circle cx={12} cy={12} r={9} /><Path d="M3 12h18M12 3c3 3 3 15 0 18M12 3c-3 3-3 15 0 18" /></>,
  next: <Path d="m9 6 6 6-6 6" />,
  send: <Path d="M12 15V3M7 8l5-5 5 5M5 13v7h14v-7" />,
  stop: <Rect x={5} y={5} width={14} height={14} rx={2} />,
};

const FILLED = ['play', 'stop'];
export type IconName = keyof typeof DRAWINGS;

export function Icon({ name, color, size = 22 }: { name: IconName; color: string; size?: number }) {
  const filled = FILLED.includes(name);
  return (
    <Svg width={size} height={size} viewBox="0 0 24 24" fill={filled ? color : 'none'}
      stroke={filled ? 'none' : color} strokeWidth={2} strokeLinecap="round" strokeLinejoin="round">
      {DRAWINGS[name]}
    </Svg>
  );
}
