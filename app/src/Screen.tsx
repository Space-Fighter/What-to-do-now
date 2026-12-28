import type { ReactNode } from 'react';
import { Text, View } from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';
import { heading, paper, slate } from './theme';

export function Screen({ title, children }: { title: string; children: ReactNode }) {
  return (
    <SafeAreaView edges={['top']} style={{ flex: 1, backgroundColor: paper }}>
      <View style={{ flex: 1, paddingHorizontal: 20 }}>
        <Text style={{ fontFamily: heading, fontSize: 36, color: slate, paddingVertical: 14 }}>{title}</Text>
        {children}
      </View>
    </SafeAreaView>
  );
}
