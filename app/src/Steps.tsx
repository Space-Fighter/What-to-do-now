import type { ReactNode } from 'react';
import { Pressable, ScrollView, Text, View } from 'react-native';
import { useSafeAreaInsets } from 'react-native-safe-area-context';
import { Scene } from './Glass';
import { Icon } from './Icon';
import { accent, font, halo, useLook } from './look';
import { BigButton, words } from './parts';

export function Quiet({ text, onPress }: { text: string; onPress: () => void }) {
  const { colors, mode } = useLook();
  return (
    <Pressable onPress={onPress} accessibilityRole="button" style={{ minHeight: 48, alignItems: 'center', justifyContent: 'center' }}>
      <Text style={[words(colors), { fontFamily: font.medium }, halo(mode)]}>{text}</Text>
    </Pressable>
  );
}

type Props = {
  step: number; of: number;          // for the bar at the top
  title: string; note: string;
  children?: ReactNode;
  onBack?: () => void;
  main?: { text: string; onPress: () => void };
  other?: { text: string; onPress: () => void };
};

/** One step of the welcome or of a walkthrough: one question, one picture, one button. */
export function Step({ step, of, title, note, children, onBack, main, other }: Props) {
  const { colors, mode } = useLook();
  const { top, bottom } = useSafeAreaInsets();
  return (
    <Scene>
      <View style={{ flex: 1, paddingTop: top + 10, paddingBottom: Math.max(bottom, 12) }}>
        <View style={{ flexDirection: 'row', alignItems: 'center', gap: 10, paddingHorizontal: 12, height: 48 }}>
          {onBack ? (
            <Pressable onPress={onBack} accessibilityRole="button" accessibilityLabel="Back" style={{ width: 44, height: 44, alignItems: 'center', justifyContent: 'center' }}>
              <Icon name="back" color={colors.text} />
            </Pressable>
          ) : <View style={{ width: 44 }} />}
          <View accessibilityRole="progressbar" accessibilityLabel={`Step ${step} of ${of}`} style={{ flex: 1, height: 8, borderRadius: 4, backgroundColor: colors.bar, overflow: 'hidden' }}>
            <View style={{ width: `${Math.round((step / of) * 100)}%`, height: '100%', borderRadius: 4, backgroundColor: accent }} />
          </View>
          <Text style={[words(colors, 13), { width: 44, textAlign: 'center' }, halo(mode)]}>{step}/{of}</Text>
        </View>

        <ScrollView key={title} style={{ flex: 1 }} contentContainerStyle={{ paddingHorizontal: 16, paddingTop: 14, paddingBottom: 16, flexGrow: 1 }}
          keyboardShouldPersistTaps="handled" showsVerticalScrollIndicator={false}>
          <Text accessibilityRole="header" style={[{ fontFamily: font.bold, fontSize: 28, lineHeight: 36, color: colors.text }, halo(mode)]}>{title}</Text>
          <Text style={[words(colors, 16), { marginTop: 4, marginBottom: 18 }, halo(mode)]}>{note}</Text>
          {children}
        </ScrollView>

        <View style={{ paddingHorizontal: 16 }}>
          {main && <BigButton {...main} />}
          {other && <Quiet {...other} />}
        </View>
      </View>
    </Scene>
  );
}
