import { Grandstander_800ExtraBold } from '@expo-google-fonts/grandstander';
import { Lexend_400Regular, Lexend_600SemiBold } from '@expo-google-fonts/lexend';
import { useFonts } from 'expo-font';
import * as Notifications from 'expo-notifications';
import { router, Stack, type Href } from 'expo-router';
import { StatusBar } from 'expo-status-bar';
import { useEffect } from 'react';
import { AppState } from 'react-native';
import { takeOpened } from '../alarms';
import { startBackgroundSync } from '../background';
import { sync } from '../sync';
import { paper } from '../theme';

// Older iPhones: also ring when the app is already open.
Notifications.setNotificationHandler({
  handleNotification: async () => ({
    shouldShowBanner: true, shouldShowList: true,
    shouldPlaySound: true, shouldSetBadge: false,
  }),
});

async function wakeUp() {
  sync().catch(() => {});
  const id = await takeOpened();  // is an alarm waiting for my answer?
  if (id) router.push({ pathname: '/alarm', params: { id } });
}

function openFrom(response: Notifications.NotificationResponse | null) {
  const url = response?.notification.request.content.data?.url;
  if (typeof url === 'string') {
    Notifications.clearLastNotificationResponse();
    router.push(url.replace('daypilot://', '') as Href);
  }
}

export default function App() {
  const [ready] = useFonts({
    Grandstander_800ExtraBold, Lexend_400Regular, Lexend_600SemiBold,
  });

  useEffect(() => {
    if (!ready) return;
    startBackgroundSync().catch(() => {});
    wakeUp();
    openFrom(Notifications.getLastNotificationResponse());
    const tapped = Notifications.addNotificationResponseReceivedListener(openFrom);
    const state = AppState.addEventListener('change', s => {
      if (s === 'active') wakeUp();
    });
    return () => { tapped.remove(); state.remove(); };
  }, [ready]);

  if (!ready) return null;
  return (
    <>
      <StatusBar style="dark" />
      <Stack screenOptions={{ headerShown: false, contentStyle: { backgroundColor: paper } }}>
        <Stack.Screen name="(tabs)" />
        <Stack.Screen name="alarm" dangerouslySingular options={{ gestureEnabled: false, animation: 'none' }} />
      </Stack>
    </>
  );
}
