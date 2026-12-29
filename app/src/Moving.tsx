import { useState } from 'react';
import { Image, Pressable, Text, View } from 'react-native';
import { quiet } from './parts';
import { useLook } from './look';

// Drawn by docs/setup/gifs/make.js.
export const MOVING: Record<string, number> = {
  'allow-notifications': require('../assets/guides/allow-notifications.gif'),
  'allow-exact': require('../assets/guides/allow-exact.gif'),
  'allow-fullscreen': require('../assets/guides/allow-fullscreen.gif'),
  'allow-battery': require('../assets/guides/allow-battery.gif'),
  'lock-and-ring': require('../assets/guides/lock-and-ring.gif'),
  'scan-code': require('../assets/guides/scan-code.gif'),
  'claude-key': require('../assets/guides/claude-key.gif'),
  'docker': require('../assets/guides/docker.gif'),
  'tailscale': require('../assets/guides/tailscale.gif'),
  'download-code': require('../assets/guides/download-code.gif'),
  'run-setup': require('../assets/guides/run-setup.gif'),
  'tunnel': require('../assets/guides/tunnel.gif'),
  'hostname': require('../assets/guides/hostname.gif'),
  'neon': require('../assets/guides/neon.gif'),
  'render-deploy': require('../assets/guides/render-deploy.gif'),
  'device-key': require('../assets/guides/device-key.gif'),
};

/** A GIF that shows what to do. It plays three times and stops. A tap plays it again. */
export function Moving({ name, says }: { name: string; says: string }) {
  const { colors } = useLook();
  const [round, setRound] = useState(0);
  return (
    <Pressable onPress={() => setRound(round + 1)} accessibilityRole="image" accessibilityLabel={`${says} Tap to play again.`}>
      <View style={{ width: '100%', aspectRatio: 480 / 340, borderRadius: 14, overflow: 'hidden', backgroundColor: '#123A4A' }}>
        <Image key={`${name}${round}`} source={MOVING[name]} resizeMode="cover" fadeDuration={0} style={{ position: 'absolute', width: '100%', height: '100%' }} />
      </View>
      <Text style={[quiet(colors), { textAlign: 'center', marginTop: 6 }]}>Tap the picture to see it again</Text>
    </Pressable>
  );
}
