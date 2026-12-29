import { router, useLocalSearchParams } from 'expo-router';
import { useState } from 'react';
import { ActivityIndicator, Text, View } from 'react-native';
import { cleanAddress } from '../address';
import { Icon } from '../Icon';
import { accent, font, useLook } from '../look';
import { Card, Field, quiet, words } from '../parts';
import { saveSettings, useSettings } from '../settings';
import { Step } from '../Steps';
import { connectTo } from '../sync';

/** Opens from the code that the server shows, with the address and the key. It always asks first:
    any page could open this screen, and it must not swap my server without my knowledge. */
export default function ConnectScreen() {
  const link = useLocalSearchParams<{ url?: string; key?: string }>();
  const settings = useSettings();
  const { colors } = useLook();
  const [typed, setTyped] = useState({ url: '', key: '' });
  const [state, setState] = useState<'ask' | 'busy' | 'waking' | 'done'>('ask');
  const [problem, setProblem] = useState('');

  const scanned = !!link.url && !!link.key;
  const url = scanned ? link.url! : typed.url, key = scanned ? link.key! : typed.key;
  const host = cleanAddress(url)?.replace('https://', '');
  const changes = settings.url && host && settings.url !== `https://${host}`;

  async function connect() {
    setProblem('');
    if (!url.trim() || !key.trim()) return setProblem('Fill in the address and the key first.');
    setState('busy');
    try {
      await connectTo(url, key, () => setState('waking'));
      setState('done');
    } catch (e) {
      setProblem(e instanceof Error ? e.message : 'That didn’t work.');
      setState('ask');
    }
  }

  async function goOn() {
    if (settings.onboarded) return router.dismissTo('/');
    await saveSettings({ welcomeStep: 5 });  // connected, so only the last page of the welcome is left
    router.dismissTo('/welcome');
  }

  const leave = () => { if (router.canGoBack()) router.back(); else router.replace('/'); };

  if (state === 'done') return (
    <Step step={1} of={1} title="Connected" note="Your plan is on this phone, and it stays up to date by itself." main={{ text: 'Go on', onPress: goOn }}>
      <Card style={{ alignItems: 'center', paddingVertical: 34 }}>
        <View style={{ width: 84, height: 84, borderRadius: 42, backgroundColor: accent, alignItems: 'center', justifyContent: 'center' }}><Icon name="check" size={46} color="#ffffff" /></View>
        <Text style={[words(colors, 17), { fontFamily: font.strong, marginTop: 14 }]}>{host}</Text>
      </Card>
    </Step>
  );

  const busy = state !== 'ask';
  return (
    <Step step={busy ? 1 : 0} of={1} onBack={busy ? undefined : leave}
      title={scanned ? 'Connect to this server?' : 'Type it in'}
      note={scanned ? 'Only go on if you scanned your own code just now.' : 'Both are shown where you started the server.'}
      main={busy ? undefined : { text: 'Connect', onPress: connect }}
      other={busy ? undefined : { text: 'Not now', onPress: leave }}>
      <Card>
        {scanned ? (
          <View style={{ flexDirection: 'row', alignItems: 'center', gap: 12, minHeight: 48 }}>
            <Icon name="server" color={colors.text} />
            <Text style={[words(colors, 17), { flex: 1, fontFamily: font.strong }]}>{host ?? 'Not a safe address'}</Text>
          </View>
        ) : <>
          <Field label="Server address" value={typed.url} onChangeText={url => setTyped(t => ({ ...t, url }))} placeholder="daygoof.onrender.com" keyboardType="url" editable={!busy} />
          <Field label="Device key" value={typed.key} onChangeText={key => setTyped(t => ({ ...t, key }))} secureTextEntry editable={!busy} />
        </>}
        {changes && <Text style={[quiet(colors), { marginTop: 8 }]}>This takes the place of {settings.url.replace('https://', '')}.</Text>}
        {!!problem && (
          <View accessibilityLiveRegion="polite" style={{ flexDirection: 'row', gap: 10, marginTop: 12 }}>
            <Icon name="warning" size={20} color={colors.text} />
            <Text style={[words(colors, 14), { flex: 1, fontFamily: font.medium }]}>{problem}</Text>
          </View>
        )}
        {busy && (
          <View accessibilityLiveRegion="polite" style={{ flexDirection: 'row', alignItems: 'center', gap: 12, marginTop: 14 }}>
            <ActivityIndicator color={accent} />
            <Text style={[words(colors, 14), { flex: 1 }]}>{state === 'waking' ? 'The server is waking up. This can take a minute.' : 'Connecting…'}</Text>
          </View>
        )}
      </Card>
    </Step>
  );
}
