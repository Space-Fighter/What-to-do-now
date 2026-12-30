import { useFocusEffect } from 'expo-router';
import { useCallback, useState } from 'react';
import { Alert, Linking, Platform, Share, Text, View } from 'react-native';
import { fetchAccount, newClaudeKey, removeClaudeKey, type Account, type ClaudeKey } from './api';
import { font, useLook } from './look';
import { BigButton, Card, Fold, quiet, toast, words } from './parts';
import { useSettings } from './settings';
import { SERVER } from './shared';
import { Quiet } from './Steps';

const CONNECTORS = 'https://claude.ai/customize/connectors';
export const openClaude = () => Linking.openURL('https://claude.ai/new').catch(() => toast('I can’t open Claude here.'));

/** Asks the server who I am, each time this page comes to the front. */
export function useAccount(): [Account | null, () => void] {
  const { url, key } = useSettings();
  const [me, setMe] = useState<Account | null>(null);
  const load = useCallback(() => {
    if (!url || url !== SERVER) return setMe(null);
    fetchAccount(url, key).then(setMe).catch(() => {});
  }, [url, key]);
  useFocusEffect(load);
  return [me, load];
}

const steps = ({ address, key }: ClaudeKey) => [
  { text: `Open ${CONNECTORS.replace('https://', '')}, best on a computer.` },
  { text: 'Press Add, then Custom, then Web. Name it DayGoof and paste this address:', copy: address },
  { text: 'Under Request headers, choose “Authorization: Bearer” and paste this key:', copy: key },
  { text: 'Press Add. Then tell Claude: “Plan my day in DayGoof.”' },
];

/** In Settings: a customer connects their own Claude, which then plans in DayGoof. It needs no AI of ours. */
export function YourClaude() {
  const [me, load] = useAccount();
  const { colors } = useLook();
  const [made, setMade] = useState<ClaudeKey | null>(null);
  const [busy, setBusy] = useState(false);
  if (!me) return null;
  const used = me.claude?.last_used;

  async function work(what: () => Promise<ClaudeKey | null>) {
    if (busy) return;
    setBusy(true);
    try { setMade(await what()); load(); } catch { toast('I can’t reach DayGoof. Please try again.'); }
    setBusy(false);
  }
  const connect = () => work(newClaudeKey);
  const again = () => Alert.alert('Make a new key?', 'The old one stops working, so you have to connect Claude again.', [
    { text: 'Keep it', style: 'cancel' }, { text: 'New key', onPress: connect },
  ]);
  const send = (key: ClaudeKey) => Share.share({ message: steps(key).map((s, i) => `${i + 1}. ${s.text}${s.copy ? `\n${s.copy}` : ''}`).join('\n\n') }).catch(() => {});

  return (
    <Fold title="Your Claude" icon="cloud" open={!!made} note={used ? 'Connected' : me.claude ? 'Waiting for its first visit' : 'Not connected'}>
      {made ? <>
        {steps(made).map(({ text, copy }, i) => (
          <View key={text} style={{ marginBottom: 12 }}>
            <Text style={words(colors, 14)}>{i + 1}. {text}</Text>
            {copy && <View style={{ marginTop: 6, padding: 12, borderRadius: 10, borderWidth: 1, borderColor: colors.line, backgroundColor: colors.row }}>
              <Text selectable style={{ fontFamily: Platform.OS === 'ios' ? 'Menlo' : 'monospace', fontSize: 14, lineHeight: 21, color: colors.text }}>{copy}</Text>
            </View>}
          </View>
        ))}
        <Text style={quiet(colors)}>I show the key only now. Whoever has it can change your plan, so send it only to yourself. Hermes and other assistants with MCP can use the same address and key.</Text>
        <BigButton text="Send the steps to myself" onPress={() => send(made)} />
        <Quiet text="Open the page here" onPress={() => { Linking.openURL(CONNECTORS).catch(() => {}); }} />
      </> : me.claude ? <>
        <Text style={quiet(colors)}>{used ? `Claude last looked at your plan on ${new Date(used).toLocaleString([], { dateStyle: 'medium', timeStyle: 'short' })}.` : 'The key is ready, but Claude hasn’t used it yet.'}</Text>
        <BigButton text="Open Claude" onPress={openClaude} />
        <Quiet text="Make a new key" onPress={again} />
        <Quiet text="Disconnect Claude" onPress={() => work(removeClaudeKey)} />
      </> : <>
        <Text style={words(colors, 14)}>Plan with your own Claude account. Claude writes the plan into DayGoof, and your phone rings.</Text>
        <Text style={[quiet(colors), { marginTop: 6 }]}>Claude’s free plan is enough. You do this once.</Text>
        <BigButton text={busy ? 'One moment…' : 'Connect my Claude'} onPress={connect} />
      </>}
    </Fold>
  );
}

/** On the Talk page, for customers whose AI is their own Claude. */
export function AskYourClaude({ me, onConnect }: { me: Account; onConnect: () => void }) {
  const { colors } = useLook();
  const ready = !!me.claude?.last_used;
  return (
    <Card style={{ marginHorizontal: 16 }}>
      <Text style={[words(colors), { fontFamily: font.strong }]}>{ready ? 'Plan in your Claude app' : 'Connect your Claude first'}</Text>
      <Text style={quiet(colors)}>{ready ? 'Say there: “Plan my day in DayGoof.” Here I do quick things: skip, done, undo, or move everything.' : 'It makes your plans, and the free plan is enough. Quick things such as skip, done or undo already work here.'}</Text>
      <BigButton text={ready ? 'Open Claude' : 'Connect my Claude'} onPress={ready ? openClaude : onConnect} />
    </Card>
  );
}
