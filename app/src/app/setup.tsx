import { router, useLocalSearchParams } from 'expo-router';
import { useEffect, useState } from 'react';
import { BackHandler, Linking, Platform, Pressable, Share, Text, View } from 'react-native';
import guides from '../guides.json';
import { Icon } from '../Icon';
import { font, useLook } from '../look';
import { Moving } from '../Moving';
import { Card, words } from '../parts';
import { Step } from '../Steps';

type Step = { gif: string; title: string; text: string; link?: string; copy?: string; scan?: boolean };
export type Kind = 'online' | 'pc' | 'domain';

/** A walkthrough: what to do on the PC, one step at a time, with a moving picture for each. */
export default function SetupScreen() {
  const { kind = 'online' } = useLocalSearchParams<{ kind?: Kind }>();
  const { colors } = useLook();
  const [at, setAt] = useState(0);
  const guide = guides[kind] ?? guides.online;
  const steps: Step[] = guide.steps;
  const { gif, title, text, link, copy, scan } = steps[at];

  const back = () => { if (at > 0) setAt(at - 1); else router.back(); };
  useEffect(() => {
    const pressed = BackHandler.addEventListener('hardwareBackPress', () => { back(); return true; });
    return () => pressed.remove();
  });

  // The steps happen on the PC, so the pages must get there too.
  const share = () => { Share.share(Platform.OS === 'ios' ? { url: guide.page } : { message: guide.page }).catch(() => {}); };

  return (
    <Step step={at + 1} of={steps.length} title={title} note={text} onBack={back}
      main={scan ? { text: 'Type it in instead', onPress: () => router.push('/connect') } : { text: 'Done, next step', onPress: () => setAt(at + 1) }}
      other={{ text: 'Send these steps to my PC', onPress: share }}>
      <Card>
        <Moving key={gif} name={gif} says={text} />
        {copy && (
          <View style={{ marginTop: 12, padding: 12, borderRadius: 10, borderWidth: 1, borderColor: colors.line, backgroundColor: colors.row }}>
            <Text selectable style={{ fontFamily: Platform.OS === 'ios' ? 'Menlo' : 'monospace', fontSize: 14, lineHeight: 21, color: colors.text }}>{copy}</Text>
          </View>
        )}
        {link && (
          <Pressable onPress={() => Linking.openURL(link)} accessibilityRole="link"
            style={{ flexDirection: 'row', alignItems: 'center', gap: 8, minHeight: 48, marginTop: 6 }}>
            <Icon name="globe" size={18} color={colors.text} />
            <Text numberOfLines={1} style={[words(colors, 14), { flex: 1, fontFamily: font.medium, textDecorationLine: 'underline' }]}>{new URL(link).host.replace('www.', '')}</Text>
          </Pressable>
        )}
      </Card>
    </Step>
  );
}
