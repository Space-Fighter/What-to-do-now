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
  person: <><Circle cx={12} cy={8} r={4} /><Path d="M4 21a8 8 0 0 1 16 0" /></>,
  mail: <><Rect x={3} y={5} width={18} height={14} rx={2} /><Path d="m4 7 8 6 8-6" /></>,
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
  photo: <><Rect x={3} y={6} width={18} height={14} rx={3} /><Circle cx={12} cy={13} r={3.500} /><Path d="M8 6l1.500-2h5L16 6" /></>,
  calendar: <><Rect x={3} y={5} width={18} height={16} rx={2} /><Path d="M3 10h18M8 3v4M16 3v4" /></>,
  plus: <Path d="M12 5v14M5 12h14" />,
  next: <Path d="m9 6 6 6-6 6" />,
  send: <Path d="M12 15V3M7 8l5-5 5 5M5 13v7h14v-7" />,
  stop: <Rect x={5} y={5} width={14} height={14} rx={2} />,
};

/** The two signs that Google and Apple ask for on their buttons. */
export function Brand({ name, color }: { name: 'google' | 'apple'; color: string }) {
  return name === 'apple' ? (
    <Svg width={20} height={20} viewBox="0 0 24 24" fill={color}>
      <Path d="M12.152 6.896c-.948 0-2.415-1.078-3.96-1.040-2.040.027-3.910 1.183-4.961 3.014-2.117 3.675-.546 9.103 1.519 12.090 1.013 1.454 2.208 3.090 3.792 3.039 1.520-.065 2.090-.987 3.935-.987 1.831 0 2.350.987 3.960.948 1.637-.026 2.676-1.480 3.676-2.948 1.156-1.688 1.636-3.325 1.662-3.415-.039-.013-3.182-1.221-3.220-4.857-.026-3.040 2.480-4.494 2.597-4.559-1.429-2.090-3.623-2.324-4.390-2.376-2-.156-3.675 1.090-4.610 1.090zM15.530 3.830c.843-1.012 1.400-2.427 1.245-3.830-1.207.052-2.662.805-3.532 1.818-.780.896-1.454 2.338-1.273 3.714 1.338.104 2.715-.688 3.559-1.701" />
    </Svg>
  ) : (
    <Svg width={20} height={20} viewBox="0 0 48 48">
      <Path fill="#EA4335" d="M24 9.500c3.540 0 6.710 1.220 9.210 3.600l6.850-6.850C35.900 2.380 30.470 0 24 0 14.620 0 6.510 5.380 2.560 13.220l7.980 6.190C12.430 13.720 17.740 9.500 24 9.500z" />
      <Path fill="#4285F4" d="M46.980 24.550c0-1.570-.150-3.090-.380-4.550H24v9.020h12.940c-.580 2.960-2.260 5.480-4.780 7.180l7.730 6c4.510-4.180 7.090-10.360 7.090-17.650z" />
      <Path fill="#FBBC05" d="M10.530 28.590c-.480-1.450-.760-2.990-.760-4.590s.270-3.140.760-4.590l-7.980-6.190C.920 16.460 0 20.120 0 24c0 3.880.920 7.540 2.560 10.780l7.970-6.190z" />
      <Path fill="#34A853" d="M24 48c6.480 0 11.930-2.130 15.890-5.810l-7.730-6c-2.150 1.450-4.920 2.300-8.160 2.300-6.260 0-11.570-4.220-13.470-9.910l-7.980 6.190C6.510 42.620 14.620 48 24 48z" />
    </Svg>
  );
}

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
