import { useEffect, type ReactNode } from 'react';
import Animated, { cancelAnimation, useAnimatedStyle, useReducedMotion, useSharedValue, withRepeat, withTiming } from 'react-native-reanimated';

/** Grows and shrinks a little while the microphone is on. */
export function Pulse({ on, children }: { on: boolean; children: ReactNode }) {
  const size = useSharedValue(1);
  const still = useReducedMotion();
  useEffect(() => {
    if (on && !still) size.value = withRepeat(withTiming(1.14, { duration: 600 }), -1, true);
    else { cancelAnimation(size); size.value = withTiming(1); }
  }, [on, still]);
  const style = useAnimatedStyle(() => ({ transform: [{ scale: size.value }] }));
  return <Animated.View style={style}>{children}</Animated.View>;
}
