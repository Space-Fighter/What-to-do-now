import { useEffect, useState } from 'react';
import { FlatList, Text, View } from 'react-native';
import { useBlocks, type Block } from '../../database';
import { Problems } from '../../Problems';
import { Screen } from '../../Screen';
import { loadSettings, type Settings } from '../../settings';
import { sync } from '../../sync';
import { body, coral, gray, leaf, line, sky, slate, strong } from '../../theme';
import { clock, today, when } from '../../time';

const NAMES: Record<string, string> = {
  github_project: 'GitHub project', leetcode: 'LeetCode', contest: 'Contest',
  striver_dsa: 'Striver DSA', college: 'College', break: 'Break', other: 'Other',
};

function isHappeningNow(b: Block, now: string) {
  return !b.status && b.start <= now && now < b.end;
}

function BlockCard({ block, isNow }: { block: Block; isNow: boolean }) {
  const color = isNow ? sky.face : line;
  return (
    <View style={{ flexDirection: 'row', gap: 14, borderWidth: 3, borderBottomWidth: 7, borderColor: color,
                   borderRadius: 18, padding: 14, marginBottom: 12, opacity: block.status ? 0.65 : 1 }}>
      <View style={{ width: 56 }}>
        <Text style={{ fontFamily: strong, fontSize: 18, color: slate }}>{block.start}</Text>
        <Text style={{ fontFamily: body, fontSize: 14, color: gray }}>{block.end}</Text>
      </View>
      <View style={{ flex: 1 }}>
        <Text style={{ fontFamily: strong, fontSize: 18, color: slate }}>{block.title}</Text>
        <Text style={{ fontFamily: body, fontSize: 14, color: gray }}>{NAMES[block.category]}{isNow ? '  ·  now' : ''}</Text>
        {block.notes && <Text style={{ fontFamily: body, fontSize: 15, color: slate }}>{block.notes}</Text>}
      </View>
      {block.status && (
        <Text style={{ fontFamily: strong, fontSize: 15, color: block.status === 'done' ? leaf.edge : coral.edge }}>
          {block.status === 'done' ? '✓ Done' : 'Skipped'}
        </Text>
      )}
    </View>
  );
}

export default function TodayScreen() {
  const [now, setNow] = useState(new Date());
  const blocks = useBlocks(today(now));
  const [refreshing, setRefreshing] = useState(false);
  const [settings, setSettings] = useState<Settings>();

  useEffect(() => { loadSettings().then(setSettings); }, [blocks, now]);
  useEffect(() => {
    const timer = setInterval(() => setNow(new Date()), 20_000);
    return () => clearInterval(timer);
  }, []);

  async function refresh() {
    setRefreshing(true);
    try { await sync(); } catch { /* the saved plan stays */ }
    setSettings(await loadSettings());
    setRefreshing(false);
  }

  const news = !settings ? ''
    : !settings.url ? 'Add your server address in Settings.'
    : settings.needsNewKey ? 'Key not accepted. Paste a new one in Settings.'
    : settings.lastSync ? `Last synced ${when(settings.lastSync)}` : 'Not synced yet. Pull down.';

  return (
    <Screen title="Today">
      <FlatList
        data={blocks}
        keyExtractor={b => b.id}
        renderItem={({ item }) =>
          <BlockCard block={item} isNow={isHappeningNow(item, clock(now))} />}
        refreshing={refreshing}
        onRefresh={refresh}
        ListHeaderComponent={<>
          <Problems />
          <Text style={{ fontFamily: body, fontSize: 15, color: gray, marginBottom: 14 }}>{news}</Text>
        </>}
        ListEmptyComponent={
          <Text style={{ fontFamily: body, fontSize: 18, color: slate }}>
            No plan for today. Tell Claude about your day.
          </Text>}
      />
    </Screen>
  );
}
