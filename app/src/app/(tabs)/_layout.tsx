import { Tabs } from 'expo-router';
import { Text } from 'react-native';
import { gray, leaf, slate, strong } from '../../theme';

const tab = (title: string, icon: string) => ({
  title,
  tabBarIcon: ({ focused }: { focused: boolean }) =>
    <Text style={{ fontSize: 22, opacity: focused ? 1 : 0.5 }}>{icon}</Text>,
});

export default function TabsLayout() {
  return (
    <Tabs screenOptions={{
      headerShown: false,
      tabBarActiveTintColor: slate,
      tabBarInactiveTintColor: gray,
      tabBarLabelStyle: { fontFamily: strong, fontSize: 13 },
      tabBarStyle: { borderTopColor: leaf.face, borderTopWidth: 3, height: 84, paddingTop: 6 },
    }}>
      <Tabs.Screen name="index" options={tab('Today', '⏰')} />
      <Tabs.Screen name="history" options={tab('History', '🔥')} />
      <Tabs.Screen name="settings" options={tab('Settings', '⚙️')} />
    </Tabs>
  );
}
