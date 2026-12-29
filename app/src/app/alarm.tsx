import { useKeepAwake } from 'expo-keep-awake';
import { router, useLocalSearchParams } from 'expo-router';
import * as Speech from 'expo-speech';
import { useEffect } from 'react';
import { BackHandler, Platform, Text, View } from 'react-native';
import { sentenceFor, snooze, stopRinging, testBlock } from '../alarms';
import { ChunkyButton } from '../ChunkyButton';
import { useBlock } from '../database';
import { answer } from '../sync';
import { body, coral, heading, leaf, sky, slate, sun } from '../theme';
import { say } from '../voice';

export default function AlarmScreen() {
  const { id } = useLocalSearchParams<{ id: string }>();
  const planned = useBlock(id);
  const isTest = id === testBlock().id;
  const block = isTest ? testBlock() : planned;
  useKeepAwake();

  // On Android the ringing service speaks. On iPhone this screen does.
  useEffect(() => {
    if (block && Platform.OS === 'ios') say(sentenceFor(block));
  }, [block?.id]);

  // The back button must not hide an alarm that still rings.
  useEffect(() => {
    const back = BackHandler.addEventListener('hardwareBackPress', () => true);
    return () => back.remove();
  }, []);

  async function finishWith(action: string) {
    await stopRinging(id);
    Speech.stop();
    if (block) {
      if (action === 'snooze') await snooze(block, 10);  // first, so it can't get lost
      if (!isTest) await answer(id, action);
    }
    router.replace('/');
  }

  return (
    <View style={{ flex: 1, backgroundColor: sky.face, padding: 28, justifyContent: 'space-between' }}>
      <View style={{ marginTop: 90 }}>
        <Text style={{ fontFamily: heading, fontSize: 72, color: sky.ink }}>{block?.start}</Text>
        <Text style={{ fontFamily: heading, fontSize: 36, color: slate }}>{block?.title ?? 'Time for your task'}</Text>
        <Text style={{ fontFamily: body, fontSize: 20, color: slate }}>
          {block ? `Until ${block.end}. ${block.notes ?? ''}` : ''}
        </Text>
      </View>
      <View style={{ gap: 22, marginBottom: 40 }}>
        <ChunkyButton text="Done" color={leaf} onPress={() => finishWith('done')} />
        <ChunkyButton text="Snooze 10 minutes" color={sun} onPress={() => finishWith('snooze')} />
        <ChunkyButton text="Skip" color={coral} onPress={() => finishWith('skip')} />
      </View>
    </View>
  );
}
