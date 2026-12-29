// Small pieces that several screens share.
import { useEffect, useState, type ReactNode } from 'react';
import { Pressable, Text, TextInput, View, type StyleProp, type TextInputProps, type TextStyle, type ViewStyle } from 'react-native';
import Animated, { FadeInDown, FadeOutDown } from 'react-native-reanimated';
import { useSafeAreaInsets } from 'react-native-safe-area-context';
import { Glass } from './Glass';
import { Icon, type IconName } from './Icon';
import { accent, controls, font, useLook, type Colors } from './look';

export const words = (c: Colors, size = 15): TextStyle => ({ fontFamily: font.normal, fontSize: size, lineHeight: Math.round(size * 1.45), color: c.text });
export const quiet = (c: Colors): TextStyle => ({ ...words(c, 13), color: c.soft });

export function Card({ children, style }: { children: ReactNode; style?: StyleProp<ViewStyle> }) {
  return <Glass style={[{ paddingVertical: 14, paddingHorizontal: 16, marginBottom: controls.shape.cardGap }, style]}>{children}</Glass>;
}

/** The one important button of a page: white on dark, black on light. */
export function BigButton({ text, icon, onPress }: { text: string; icon?: IconName; onPress: () => void }) {
  const { mode } = useLook();
  const [back, ink] = mode === 'dark' ? ['#ffffff', '#111111'] : ['#111511', '#ffffff'];
  return (
    <Pressable onPress={onPress} accessibilityRole="button" style={({ pressed }) => ({
      minHeight: 50, borderRadius: 25, backgroundColor: back, marginTop: 14, paddingHorizontal: 16, opacity: pressed ? 0.75 : 1,
      flexDirection: 'row', alignItems: 'center', justifyContent: 'center', gap: 8,
    })}>
      {icon && <Icon name={icon} color={ink} />}
      <Text style={{ fontFamily: font.bold, fontSize: 16, color: ink }}>{text}</Text>
    </Pressable>
  );
}

/** One line to type in, with its name above it. */
export function Field({ label, ...input }: TextInputProps & { label: string }) {
  const { colors } = useLook();
  return (
    <View style={{ marginTop: 10 }}>
      <Text style={quiet(colors)}>{label}</Text>
      <TextInput {...input} accessibilityLabel={label} autoCapitalize="none" autoCorrect={false} placeholderTextColor={colors.soft}
        style={{ height: 48, marginTop: 4, paddingHorizontal: 12, borderWidth: 1, borderColor: colors.line, borderRadius: 10, backgroundColor: colors.row, fontFamily: font.normal, fontSize: 16, color: colors.text }} />
    </View>
  );
}

/** A card that opens when I tap its head. */
export function Fold({ title, note, icon, open: first = false, children }: {
  title: string; note: string; icon: IconName; open?: boolean; children: ReactNode;
}) {
  const { colors } = useLook();
  const [open, setOpen] = useState(first);
  return (
    <Card>
      <Pressable onPress={() => setOpen(!open)} accessibilityRole="button" accessibilityState={{ expanded: open }}
        style={{ flexDirection: 'row', alignItems: 'center', gap: 12, minHeight: 44 }}>
        <Icon name={icon} color={colors.text} />
        <View style={{ flex: 1 }}>
          <Text style={[words(colors), { fontFamily: font.medium }]}>{title}</Text>
          <Text numberOfLines={1} style={quiet(colors)}>{note}</Text>
        </View>
        <View style={{ transform: [{ rotate: open ? '180deg' : '0deg' }] }}><Icon name="down" color={colors.text} /></View>
      </Pressable>
      {open && <View style={{ marginTop: 12 }}>{children}</View>}
    </Card>
  );
}

/** One sound or one voice: tap the name to choose it, tap the round button to hear it. */
export function PlayRow({ name, chosen, playing, onChoose, onPlay }: {
  name: string; chosen: boolean; playing: boolean; onChoose: () => void; onPlay: () => void;
}) {
  const { colors } = useLook();
  return (
    <View style={{
      flexDirection: 'row', alignItems: 'center', marginBottom: 6, paddingLeft: 12, paddingRight: 4,
      borderWidth: 1, borderColor: chosen ? accent : colors.line, borderRadius: controls.shape.rowRadius,
      backgroundColor: chosen ? `${accent}2e` : colors.row,
    }}>
      <Pressable onPress={onChoose} accessibilityRole="radio" accessibilityState={{ checked: chosen }}
        style={{ flex: 1, flexDirection: 'row', alignItems: 'center', gap: 12, minHeight: 50 }}>
        <View style={{ width: 18, height: 18, borderRadius: 9, borderWidth: 1.5, borderColor: chosen ? accent : colors.soft, alignItems: 'center', justifyContent: 'center' }}>
          {chosen && <View style={{ width: 9, height: 9, borderRadius: 5, backgroundColor: accent }} />}
        </View>
        <Text style={[words(colors, 14), { flex: 1 }]}>{name}</Text>
      </Pressable>
      <Pressable onPress={onPlay} accessibilityRole="button" accessibilityLabel={`${playing ? 'Stop' : 'Play'} ${name}`}
        style={{ width: 46, height: 46, alignItems: 'center', justifyContent: 'center' }}>
        <View style={{ width: 34, height: 34, borderRadius: 17, alignItems: 'center', justifyContent: 'center', backgroundColor: playing ? accent : colors.line }}>
          <Icon name={playing ? 'stop' : 'play'} size={14} color={playing ? '#ffffff' : colors.text} />
        </View>
      </Pressable>
    </View>
  );
}

/** Several short choices next to each other. */
export function Choices<T extends string | number>({ all, now, name = String, onChoose }: {
  all: T[]; now: T; name?: (t: T) => string; onChoose: (t: T) => void;
}) {
  const { colors } = useLook();
  return (
    <View style={{ flexDirection: 'row', gap: 6, marginTop: 8 }}>
      {all.map(one => (
        <Pressable key={one} onPress={() => onChoose(one)} accessibilityRole="radio" accessibilityState={{ checked: one === now }}
          style={{
            flex: 1, minHeight: 44, alignItems: 'center', justifyContent: 'center', borderRadius: 10, borderWidth: 1,
            borderColor: one === now ? accent : colors.line, backgroundColor: one === now ? `${accent}38` : colors.row,
          }}>
          <Text style={[words(colors, 14), one === now && { fontFamily: font.strong }]}>{name(one)}</Text>
        </Pressable>
      ))}
    </View>
  );
}

export function Toggle({ text, on, onChange }: { text: string; on: boolean; onChange: (on: boolean) => void }) {
  const { colors } = useLook();
  return (
    <Pressable onPress={() => onChange(!on)} accessibilityRole="switch" accessibilityState={{ checked: on }}
      style={{ flexDirection: 'row', alignItems: 'center', justifyContent: 'space-between', gap: 12, minHeight: 48 }}>
      <Text style={[words(colors, 14), { flex: 1 }]}>{text}</Text>
      <View style={{ width: 48, height: 28, borderRadius: 14, padding: 3, backgroundColor: on ? accent : colors.line, alignItems: on ? 'flex-end' : 'flex-start' }}>
        <View style={{ width: 22, height: 22, borderRadius: 11, backgroundColor: '#ffffff' }} />
      </View>
    </Pressable>
  );
}

/** A line above a new group inside a card. */
export function Caption({ children }: { children: ReactNode }) {
  const { colors } = useLook();
  return <Text style={[words(colors, 14), { marginTop: 14, paddingTop: 12, borderTopWidth: 1, borderTopColor: colors.line }]}>{children}</Text>;
}

// ---- short messages at the bottom

let show: (text: string) => void = () => {};
export const toast = (text: string) => show(text);

export function Toasts() {
  const { bottom } = useSafeAreaInsets();
  const [text, setText] = useState('');
  useEffect(() => {
    let timer: ReturnType<typeof setTimeout>;
    show = t => { setText(t); clearTimeout(timer); timer = setTimeout(() => setText(''), 4000); };
    return () => clearTimeout(timer);
  }, []);
  if (!text) return null;
  return (
    <Animated.View entering={FadeInDown.duration(180)} exiting={FadeOutDown.duration(180)} pointerEvents="none"
      accessibilityLiveRegion="polite"
      style={{ position: 'absolute', left: 16, right: 16, bottom: Math.max(bottom, 12) + 80, padding: 14, borderRadius: 14, backgroundColor: 'rgba(10,14,16,0.94)' }}>
      <Text style={{ fontFamily: font.normal, fontSize: 14, color: '#ffffff', textAlign: 'center' }}>{text}</Text>
    </Animated.View>
  );
}
