import { useEffect } from 'react';
import { ScrollView, Text, View } from 'react-native';
import { useDays } from '../../database';
import { Screen } from '../../Screen';
import { streak } from '../../streak';
import { syncHistory } from '../../sync';
import { body, gray, heading, leaf, line, slate, strong, sun } from '../../theme';
import { shortDay, today } from '../../time';

export default function HistoryScreen() {
  const days = useDays();
  useEffect(() => { syncHistory().catch(() => {}); }, []);
  const count = streak(days, today());

  return (
    <Screen title="History">
      <ScrollView>
        <View style={{ backgroundColor: sun.face, borderRadius: 18, borderBottomWidth: 6, borderColor: sun.edge, padding: 18, marginBottom: 20 }}>
          <Text style={{ fontFamily: heading, fontSize: 30, color: sun.ink }}>{count} {count === 1 ? 'day' : 'days'} in a row</Text>
          <Text style={{ fontFamily: body, fontSize: 15, color: sun.ink }}>A day counts when at least 70% is done.</Text>
        </View>
        {days.map(d => (
          <View key={d.day} style={{ marginBottom: 14 }}>
            <Text style={{ fontFamily: strong, fontSize: 15, color: slate }}>{shortDay(d.day)}   {d.done} of {d.total}   {d.percent_done}%</Text>
            <View style={{ height: 16, borderRadius: 8, backgroundColor: line, marginTop: 4 }}>
              <View style={{ height: 16, borderRadius: 8, width: `${d.percent_done}%`, backgroundColor: d.percent_done >= 70 ? leaf.face : gray }} />
            </View>
          </View>
        ))}
        {days.length === 0 && <Text style={{ fontFamily: body, fontSize: 18, color: slate }}>Your finished days will appear here.</Text>}
      </ScrollView>
    </Screen>
  );
}
