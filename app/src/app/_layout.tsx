import { Poppins_400Regular } from '@expo-google-fonts/poppins/400Regular';
import { Poppins_500Medium } from '@expo-google-fonts/poppins/500Medium';
import { Poppins_600SemiBold } from '@expo-google-fonts/poppins/600SemiBold';
import { Poppins_700Bold } from '@expo-google-fonts/poppins/700Bold';
import { useFonts } from 'expo-font';
import * as Notifications from 'expo-notifications';
import { router, Stack, type Href } from 'expo-router';
import { StatusBar } from 'expo-status-bar';
import { useEffect, useState } from 'react';
import { AppState } from 'react-native';
import { takeOpened } from '../alarms';
import { startBackgroundSync } from '../background';
import { loadSettings } from '../settings';
import { sync } from '../sync';
import { useLook } from '../look';
import { TESTING } from '../shared';
import { applyWake, takeWoken } from '../wake';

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
  if (id) return router.push({ pathname: '/alarm', params: { id } });
  if (await takeWoken()) return router.push('/wake');
  applyWake().catch(() => {});  // Android ends the listener after a restart
}

function openFrom(response: Notifications.NotificationResponse | null) {
  const url = response?.notification.request.content.data?.url;
  if (typeof url === 'string') {
    Notifications.clearLastNotificationResponse();
    router.push(url.replace('daygoof://', '') as Href);
  }
}

export default function App() {
  const { mode } = useLook();
  const [loaded, setLoaded] = useState(false);
  useEffect(() => { loadSettings().finally(() => setLoaded(true)); }, []);
  const [fonts] = useFonts({
    Poppins_400Regular, Poppins_500Medium, Poppins_600SemiBold, Poppins_700Bold,
  });
  const ready = fonts && loaded;  // the settings say whether the welcome comes first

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
      <StatusBar style={mode === 'dark' ? 'light' : 'dark'} />
      <Stack screenOptions={{ headerShown: false, contentStyle: { backgroundColor: '#1a2226' } }}>
        <Stack.Screen name="(tabs)" />
        <Stack.Screen name="welcome" dangerouslySingular options={{ animation: 'fade' }} />
        <Stack.Protected guard={TESTING}>
          <Stack.Screen name="setup" options={{ animation: 'slide_from_right' }} />
          <Stack.Screen name="connect" dangerouslySingular options={{ animation: 'fade' }} />
          <Stack.Screen name="own" options={{ animation: 'slide_from_right' }} />
        </Stack.Protected>
        <Stack.Screen name="knows" options={{ animation: 'slide_from_right' }} />
        <Stack.Screen name="photo" options={{ animation: 'slide_from_right' }} />
        <Stack.Screen name="signed-in" dangerouslySingular options={{ animation: 'fade' }} />
        <Stack.Screen name="alarm" dangerouslySingular options={{ gestureEnabled: false, animation: 'none' }} />
        <Stack.Screen name="wake" dangerouslySingular options={{ animation: 'fade' }} />
      </Stack>
    </>
  );
}
