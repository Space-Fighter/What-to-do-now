import { router } from 'expo-router';
import { useEffect, useState } from 'react';
import { ActivityIndicator, Pressable, Text, View } from 'react-native';
import { Brand, Icon } from './Icon';
import { accent, font, useLook } from './look';
import { BigButton, Card, Field, quiet, words } from './parts';
import { SERVER, TESTING } from './shared';
import { checkCode, openProvider, sendCode, ways, type Ways } from './signin';
import { Quiet } from './Steps';

/** Google, Apple, or a code by email. Shows only what the server offers. */
export function SignIn({ onDone }: { onDone: () => void }) {
  const { colors } = useLook();
  const [offer, setOffer] = useState<Ways | null>(null);
  const [email, setEmail] = useState('');
  const [code, setCode] = useState<string | null>(null);  // null: no code was sent yet
  const [busy, setBusy] = useState('');
  const [problem, setProblem] = useState('');

  /** One thing at a time, and every problem in words. */
  async function run(what: string, work: () => Promise<unknown>) {
    if (busy) return;
    setBusy(what);
    setProblem('');
    try {
      await work();
    } catch (e) {
      setProblem(e instanceof Error ? e.message : 'That didn’t work.');
    }
    setBusy('');
  }
  const look = () => run('Getting ready…', async () => setOffer(await ways(() => setBusy('Waking up. This can take a minute.'))));
  useEffect(() => { if (SERVER) look(); }, []);

  const send = () => run('Sending the code…', async () => {
    if (!/^\S+@\S+\.\S+$/.test(email.trim())) throw new Error('This isn’t an email address yet.');
    await sendCode(email.trim());
    setCode('');
  });
  const check = () => run('Signing you in…', async () => {
    if (code!.length < 6) throw new Error('The code has six digits.');
    await checkCode(email.trim(), code!);
    onDone();
  });
  const none = !SERVER || (offer && !offer.google && !offer.apple && !offer.email);

  return <>
    <Card>
      {none && <Text style={words(colors)}>Accounts open soon. Until then, you can try a sample day.</Text>}
      {offer && code === null && (['google', 'apple'] as const).filter(way => offer[way]).map(way => (
        <Pressable key={way} onPress={() => run('Opening the browser…', () => openProvider(way))} accessibilityRole="button"
          style={{ flexDirection: 'row', alignItems: 'center', justifyContent: 'center', gap: 12, height: 52, marginVertical: 5, borderRadius: 26, borderWidth: 1, borderColor: '#747775', backgroundColor: '#ffffff' }}>
          <Brand name={way} color="#000000" />
          <Text style={{ fontFamily: font.medium, fontSize: 16, color: '#1f1f1f' }}>Continue with {way === 'google' ? 'Google' : 'Apple'}</Text>
        </Pressable>
      ))}
      {offer?.email && code === null && <>
        <Field label="Or with your email" value={email} onChangeText={setEmail} placeholder="you@example.com"
          keyboardType="email-address" autoComplete="email" textContentType="emailAddress" onSubmitEditing={send} />
        <BigButton text="Send me a code" icon="mail" onPress={send} />
      </>}
      {code !== null && <>
        <Text style={words(colors)}>I sent six digits to {email.trim()}. They work for ten minutes.</Text>
        <Field label="Code" value={code} onChangeText={t => setCode(t.replace(/\D/g, '').slice(0, 6))} placeholder="123456"
          keyboardType="number-pad" autoComplete="one-time-code" textContentType="oneTimeCode" onSubmitEditing={check} />
        <BigButton text="Sign in" onPress={check} />
        <Quiet text="Use another address" onPress={() => { setCode(null); setProblem(''); }} />
      </>}
      {!!problem && (
        <View accessibilityLiveRegion="polite" style={{ flexDirection: 'row', gap: 10, marginTop: 12 }}>
          <Icon name="warning" size={20} color={colors.text} />
          <Text style={[words(colors, 14), { flex: 1, fontFamily: font.medium }]}>{problem}</Text>
        </View>
      )}
      {!!busy && (
        <View accessibilityLiveRegion="polite" style={{ flexDirection: 'row', alignItems: 'center', gap: 12, minHeight: 44 }}>
          <ActivityIndicator color={accent} />
          <Text style={[words(colors, 14), { flex: 1 }]}>{busy}</Text>
        </View>
      )}
      {SERVER && !offer && !busy && <BigButton text="Try again" onPress={look} />}
      <Text style={[quiet(colors), { marginTop: 10 }]}>To plan your day, I send what you tell me to Claude, an AI by Anthropic.</Text>
    </Card>
    {TESTING && <Quiet text="I run my own server" onPress={() => router.push('/own')} />}
  </>;
}
