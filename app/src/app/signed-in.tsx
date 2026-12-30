import { router, useLocalSearchParams } from 'expo-router';
import { useEffect, useRef, useState } from 'react';
import { ActivityIndicator } from 'react-native';
import { accent } from '../look';
import { Card } from '../parts';
import { loadSettings, saveSettings } from '../settings';
import { finish } from '../signin';
import { Step } from '../Steps';

/** The browser comes back here after Google or Apple, with a code that works once. */
export default function SignedInScreen() {
  const { code, error } = useLocalSearchParams<{ code?: string; error?: string }>();
  const [problem, setProblem] = useState('');
  const started = useRef('');

  async function to(welcomeStep: number) {
    await saveSettings({ welcomeStep });
    router.dismissTo('/welcome');
  }

  useEffect(() => {
    if (error === 'stopped') { to(4); return; }  // I pressed Cancel, so there is nothing to explain
    if (!code) return setProblem(error ?? 'The sign-in broke off. Please try again.');
    if (started.current === code) return;
    started.current = code;
    (async () => {
      const { key, verifier } = await loadSettings();
      if (key && !verifier) return router.replace('/');  // an old link, opened again: I am signed in already
      await finish(code);
      await to(5);
    })().catch(e => setProblem(e instanceof Error ? e.message : 'That didn’t work.'));
  }, [code, error]);

  if (problem) return <Step step={0} of={1} title="That didn’t work" note={problem} main={{ text: 'Try again', onPress: () => to(4) }} />;
  return (
    <Step step={0} of={1} title="Signing you in" note="One moment.">
      <Card style={{ alignItems: 'center', paddingVertical: 34 }}><ActivityIndicator color={accent} size="large" /></Card>
    </Step>
  );
}
