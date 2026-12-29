import { useEffect } from 'react';
import { Text, View } from 'react-native';
import { useDays } from '../../database';
import { Icon, type IconName } from '../../Icon';
import { accent, controls, font, useLook } from '../../look';
import { Card, quiet, words } from '../../parts';
import { Screen } from '../../Screen';
import { lastWeek, streak } from '../../streak';
import { syncHistory } from '../../sync';
import { shortDay, today } from '../../time';

function Tile({ icon, value, note }: { icon: IconName; value: string; note: string }) {
  const { colors } = useLook();
  return (
    <Card style={{ flex: 1, marginBottom: 0 }}>
      <Icon name={icon} color={colors.text} />
      <Text style={{ fontFamily: font.bold, fontSize: 26, lineHeight: 34, marginTop: 6, color: colors.text }}>{value}</Text>
      <Text style={quiet(colors)}>{note}</Text>
    </Card>
  );
}

export default function HistoryScreen() {
  const days = useDays();
  const { colors } = useLook();
  useEffect(() => { syncHistory().catch(() => {}); }, []);
  const row = streak(days, today());
  const week = lastWeek(days, today());
  const done = week.reduce((sum, d) => sum + d.done, 0), total = week.reduce((sum, d) => sum + d.total, 0);

  return (
    <Screen title="History" note="A day counts when at least 70% is done">
      <View style={{ flexDirection: 'row', gap: controls.shape.cardGap, marginBottom: controls.shape.cardGap }}>
        <Tile icon="flame" value={`${row} ${row === 1 ? 'day' : 'days'}`} note="in a row" />
        <Tile icon="done" value={`${done} of ${total}`} note="tasks in 7 days" />
      </View>
      <Card>
        <Text style={[words(colors), { fontFamily: font.medium }]}>Done each day</Text>
        <View style={{ flexDirection: 'row', gap: 8, height: 170, marginTop: 12 }}>
          {week.map(d => (
            <View key={d.day} accessible accessibilityLabel={`${shortDay(d.day)}: ${d.total ? `${d.percent_done}%` : 'no plan'}`} style={{ flex: 1, justifyContent: 'flex-end', alignItems: 'center', gap: 4 }}>
              <Text maxFontSizeMultiplier={1.1} style={[quiet(colors), { fontSize: 12 }]}>{d.total ? `${d.percent_done}%` : '–'}</Text>
              <View style={{ width: '100%', height: Math.max(3, d.percent_done * 1.1), borderRadius: 6, backgroundColor: d.percent_done >= 70 ? accent : colors.soft }} />
              <Text maxFontSizeMultiplier={1.1} style={[quiet(colors), { fontSize: 12 }]}>{shortDay(d.day).slice(0, 3)}</Text>
            </View>
          ))}
        </View>
      </Card>
      {days.length === 0 && <Card><Text style={words(colors)}>Your finished days will appear here.</Text></Card>}
      {days.slice(0, 30).map(d => (
        <Card key={d.day} style={{ flexDirection: 'row', justifyContent: 'space-between' }}>
          <Text style={words(colors)}>{shortDay(d.day)}</Text>
          <Text style={[words(colors), { fontFamily: font.strong }]}>{d.done} of {d.total}</Text>
        </Card>
      ))}
    </Screen>
  );
}
