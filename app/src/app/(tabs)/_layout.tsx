import { Redirect, Tabs } from 'expo-router';
import { useEffect, useState } from 'react';
import { Keyboard, Pressable, Text, useWindowDimensions } from 'react-native';
import { useSafeAreaInsets } from 'react-native-safe-area-context';
import { SolidGlass } from '../../Glass';
import { Icon, type IconName } from '../../Icon';
import { font, useLook } from '../../look';
import { Toasts } from '../../parts';
import { BAR, barTop } from '../../Screen';
import { useSettings } from '../../settings';

const PAGES: Record<string, { title: string; icon: IconName }> = {
  index: { title: 'Today', icon: 'clock' },
  talk: { title: 'Talk', icon: 'mic' },
  history: { title: 'History', icon: 'bars' },
  settings: { title: 'Settings', icon: 'gear' },
};

type BarProps = {
  state: { index: number; routes: { key: string; name: string }[] };
  navigateToTab: (key: string) => void;
};

function Bar({ state, navigateToTab }: BarProps) {
  const { colors } = useLook();
  const { width, height } = useWindowDimensions();
  const { bottom } = useSafeAreaInsets();
  const [typing, setTyping] = useState(false);
  useEffect(() => {
    const open = Keyboard.addListener('keyboardDidShow', () => setTyping(true));
    const shut = Keyboard.addListener('keyboardDidHide', () => setTyping(false));
    return () => { open.remove(); shut.remove(); };
  }, []);
  if (typing) return null;

  return (
    <SolidGlass radius={26} at={{ x: 12, y: barTop(height, bottom), width: width - 24, height: BAR }}
      style={{ flexDirection: 'row', padding: 6 }}>
      {state.routes.filter(r => PAGES[r.name]).map(route => {
        const { title, icon } = PAGES[route.name];
        const here = state.routes[state.index].key === route.key;
        const color = here ? colors.text : colors.soft;
        return (
          <Pressable key={route.key} onPress={() => navigateToTab(route.key)} accessibilityRole="tab" accessibilityState={{ selected: here }}
            style={{ flex: 1, height: 54, borderRadius: 20, alignItems: 'center', justifyContent: 'center', gap: 2, backgroundColor: here ? colors.line : 'transparent' }}>
            <Icon name={icon} color={color} />
            <Text maxFontSizeMultiplier={1.2} style={{ fontFamily: here ? font.strong : font.medium, fontSize: 13, color }}>{title}</Text>
          </Pressable>
        );
      })}
    </SolidGlass>
  );
}

export default function TabsLayout() {
  const { onboarded, url } = useSettings();
  if (!onboarded && !url) return <Redirect href="/welcome" />;
  return (
    <>
      <Tabs screenOptions={{ headerShown: false, tabBarStyle: { position: 'absolute' } }} tabBar={props => <Bar {...props} />}>
        {Object.entries(PAGES).map(([name, { title }]) => <Tabs.Screen key={name} name={name} options={{ title }} />)}
      </Tabs>
      <Toasts />
    </>
  );
}
