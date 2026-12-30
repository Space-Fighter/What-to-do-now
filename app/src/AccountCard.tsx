import { router } from 'expo-router';
import { useState } from 'react';
import { Alert, Text, View } from 'react-native';
import { fetchAccount, type Account } from './api';
import { accent, font, useLook } from './look';
import { BigButton, Fold, quiet, toast, words } from './parts';
import { saveSettings, useSettings } from './settings';
import { SERVER, TESTING } from './shared';
import { deleteAccount, signOut } from './signin';
import { Quiet } from './Steps';

async function toSignIn() {
  await saveSettings({ welcomeStep: 4 });
  router.push('/welcome');
}

/** Who I am here, how much of today's thinking is used, and the way out. */
export function AccountCard() {
  const { url, needsNewKey } = useSettings();
  const other = url !== SERVER;
  if (url && other && TESTING) return null;  // my own server has no accounts
  if (other) return (
    <Fold title="Account" icon="person" note="Not signed in" open>
      <BigButton text="Sign in" onPress={toSignIn} />
    </Fold>
  );
  return <Fold title="Account" icon="person" note={needsNewKey ? 'Please sign in again' : 'Signed in'} open={needsNewKey}><Mine /></Fold>;
}

function Mine() {
  const { colors } = useLook();
  const { url, key, needsNewKey } = useSettings();
  const [me, setMe] = useState<Account | null>(null);
  const [asked, setAsked] = useState(false);
  const [busy, setBusy] = useState(false);
  if (!asked) { setAsked(true); fetchAccount(url, key).then(setMe).catch(() => {}); }

  async function leave(how: () => Promise<void>) {
    setBusy(true);
    try {
      await how();
    } catch {
      toast('I can’t reach DayGoof. Nothing was deleted.');
      setBusy(false);
    }
  }
  const askFirst = () => Alert.alert('Delete your account?', 'Your plans, your history and everything I remember are deleted now, for good.', [
    { text: 'Keep it', style: 'cancel' },
    { text: 'Delete', style: 'destructive', onPress: () => leave(deleteAccount) },
  ]);

  if (needsNewKey) return <BigButton text="Sign in" onPress={toSignIn} />;
  return <>
    <Text style={[words(colors, 16), { fontFamily: font.strong }]}>{me?.name ?? '…'}</Text>
    {me?.email && <Text style={quiet(colors)}>{me.email}</Text>}
    {me?.used_today != null && <>
      <View style={{ height: 8, borderRadius: 4, marginTop: 14, backgroundColor: colors.bar, overflow: 'hidden' }}>
        <View style={{ width: `${me.used_today}%`, height: '100%', backgroundColor: accent }} />
      </View>
      <Text style={[quiet(colors), { marginTop: 4 }]}>{me.used_today}% of today’s thinking is used. It starts again tomorrow.</Text>
    </>}
    <BigButton text={busy ? 'One moment…' : 'Sign out'} onPress={() => { if (!busy) leave(signOut); }} />
    <Quiet text="Delete my account" onPress={askFirst} />
  </>;
}
