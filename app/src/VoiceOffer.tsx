import type { ReactNode } from 'react';
import { Pressable, Text, View } from 'react-native';
import { getVoice, Native, useDownload } from './engine';
import { accent, font, onAccent, useChatLook, useLook } from './look';
import { Card, quiet, words } from './parts';
import { saveSettings, useSettings } from './settings';

const GlassBox = ({ children, inset }: { children: ReactNode; inset?: boolean }) => <Card style={inset && { marginHorizontal: 16 }}>{children}</Card>;
function SolidBox({ children }: { children: ReactNode; inset?: boolean }) {
  const { colors } = useChatLook();
  return <View style={{ marginHorizontal: 16, marginBottom: 10, padding: 16, borderRadius: 18, borderWidth: 1, borderColor: colors.line, backgroundColor: colors.bar }}>{children}</View>;
}

export const sizeOfVoice = () => Native ? Math.round(Native.size() / 1_000_000) : 0;
const STEPS = { none: '', download: 'Loading the voice', unpack: 'Unpacking it', check: 'Testing it on this phone', ready: '', failed: '' };

/** How far the download is. */
export function VoiceProgress() {
  const { colors } = useLook();
  const { step, part } = useDownload();
  if (!STEPS[step]) return null;
  return (
    <View accessibilityLiveRegion="polite" style={{ marginTop: 6 }}>
      <Text style={quiet(colors)}>{STEPS[step]}{step === 'check' ? '…' : `, ${Math.round(part * 100)} of 100`}</Text>
      <View style={{ height: 8, borderRadius: 4, marginTop: 6, backgroundColor: colors.line, overflow: 'hidden' }}>
        <View style={{ width: `${Math.round(part * 100)}%`, height: 8, backgroundColor: accent }} />
      </View>
    </View>
  );
}

/** Offers the natural voice until I have it, or say "Not now". It stays in Settings. */
export function VoiceOffer({ solid = false }: { solid?: boolean }) {
  const chat = useChatLook(), look = useLook();
  const plain = solid && !chat.glass;
  const { colors } = plain ? chat : look;
  const { voiceLater } = useSettings();
  const { step, why } = useDownload();
  const busy = !!STEPS[step];
  if (!Native || step === 'ready' || (voiceLater && !busy && step !== 'failed')) return null;
  const Box = plain ? SolidBox : GlassBox;
  const button = { flex: 1, minHeight: 46, borderRadius: 23, alignItems: 'center', justifyContent: 'center' } as const;
  return (
    <Box inset={solid}>
      <Text style={[words(colors), { fontFamily: font.strong }]}>Get my new voice</Text>
      <Text style={quiet(colors)}>{step === 'failed' ? why : `Without it, I speak with your phone’s old voice. One download of ${sizeOfVoice()} MB, best over Wi-Fi. Free, and your voice stays on this phone.`}</Text>
      <VoiceProgress />
      {!busy && (
        <View style={{ flexDirection: 'row', gap: 10, marginTop: 12 }}>
          <Pressable onPress={getVoice} accessibilityRole="button" style={[button, { backgroundColor: accent }]}>
            <Text style={[words(colors), { fontFamily: font.strong, color: onAccent }]}>{step === 'failed' ? 'Try again' : 'Get it'}</Text>
          </Pressable>
          <Pressable onPress={() => saveSettings({ voiceLater: true })} accessibilityRole="button" style={[button, { borderWidth: 1, borderColor: colors.line }]}>
            <Text style={words(colors)}>Not now</Text>
          </Pressable>
        </View>
      )}
    </Box>
  );
}
