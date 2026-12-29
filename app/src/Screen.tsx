import { useRef, type ReactNode } from 'react';
import { RefreshControl, Text, useWindowDimensions, View } from 'react-native';
import Animated, { useAnimatedScrollHandler, useSharedValue } from 'react-native-reanimated';
import { useSafeAreaInsets } from 'react-native-safe-area-context';
import { Scene, type ViewRef } from './Glass';
import { accent, font, halo, useLook } from './look';

/** The space that the bar at the bottom needs. */
export const BAR = 66;
export const barTop = (height: number, bottom: number) => height - Math.max(bottom, 12) - BAR;

export function Title({ title, note }: { title: string; note: string }) {
  const { colors, mode } = useLook();
  return (
    <View style={{ marginBottom: 18 }}>
      <Text accessibilityRole="header" style={[{ fontFamily: font.bold, fontSize: 30, lineHeight: 38, color: colors.text }, halo(mode)]}>{title}</Text>
      <Text style={[{ fontFamily: font.normal, fontSize: 14, color: colors.soft }, halo(mode)]}>{note}</Text>
    </View>
  );
}

type Props = { title: string; note: string; children: ReactNode; refreshing?: boolean; onRefresh?: () => void };

/** A page that scrolls over the photo. */
export function Screen({ title, note, children, refreshing = false, onRefresh }: Props) {
  const { top, bottom } = useSafeAreaInsets();
  const { height } = useWindowDimensions();
  const scroll = useSharedValue(0);
  const content = useRef<ViewRef>(null);
  const onScroll = useAnimatedScrollHandler(e => { scroll.value = e.contentOffset.y; });

  return (
    <Scene scroll={scroll} content={content}>
      <Animated.ScrollView onScroll={onScroll} scrollEventThrottle={1} overScrollMode="never"
        keyboardShouldPersistTaps="handled" showsVerticalScrollIndicator={false}
        refreshControl={onRefresh && <RefreshControl refreshing={refreshing} onRefresh={onRefresh} colors={[accent]} tintColor={accent} progressViewOffset={top} />}>
        <View ref={content} collapsable={false} style={{ paddingHorizontal: 16, paddingTop: top + 16, paddingBottom: height - barTop(height, bottom) + 24 }}>
          <Title title={title} note={note} />
          {children}
        </View>
      </Animated.ScrollView>
    </Scene>
  );
}
