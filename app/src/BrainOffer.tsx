import { Text, View } from 'react-native';
import { canHaveBrain, getBrain, removeBrain, sizeOfBrain, useBrain } from './brain';
import { useLook } from './look';
import { BigButton, Fold, quiet, words } from './parts';
import { Quiet } from './Steps';
import { saveSettings, useSettings } from './settings';
import { Offer, Progress } from './VoiceOffer';
import { useAccount } from './YourClaude';

const STEPS = { none: '', download: 'Loading my brain', check: 'Testing it on this phone', ready: '', failed: '' };

/** Without it, a customer who doesn't pay can only say short commands. */
export function useNeedsBrain() {
  const [me] = useAccount();
  const { brainLater } = useSettings();
  const { step } = useBrain();
  return canHaveBrain && me?.thinks === false && step !== 'ready' && (!brainLater || step !== 'none');
}

export function BrainOffer({ solid }: { solid?: boolean }) {
  const { step, part, why } = useBrain();
  return <Offer solid={solid} title="Get my brain" busy={!!STEPS[step]} failed={step === 'failed'} onGet={getBrain} onLater={() => saveSettings({ brainLater: true })}
    note={step === 'failed' ? why ?? '' : `Then I understand whole sentences, not only short commands. One download of ${sizeOfBrain} GB, best over Wi-Fi. Free and without limits: it runs on this phone.`}
    progress={<Progress text={STEPS[step]} part={part} testing={step === 'check'} />} />;
}

/** In Settings. */
export function BrainCard() {
  const { colors } = useLook();
  const [me] = useAccount();
  const { brain } = useSettings();
  const { step, part, why } = useBrain();
  if (!me || (me.thinks && !me.plus)) return null;  // the server thinks for me alone
  const here = step === 'ready' && !!brain;
  const note = me.plus ? 'Gemini, paid version' : here ? 'On this phone, free' : canHaveBrain ? 'Not loaded yet. Tap to get it' : 'Not possible on this phone';
  return (
    <Fold title="Brain" icon="gear" note={note}>
      {me.plus && <Text style={words(colors, 14)}>You have the paid version: Google’s Gemini thinks for you. If its daily limit is reached, the free brain on this phone goes on.</Text>}
      {!canHaveBrain ? <Text style={quiet(colors)}>The free brain needs an Android phone with at least 4 GB of memory. Short commands such as “I’m 30 minutes late” still work.</Text>
        : here ? <>
          <Text style={quiet(colors)}>An AI on this phone understands what you write and say. It is free and has no limits.{brain === 'slow' ? ' This phone is a bit slow, so an answer can take half a minute.' : ''} Gemma by Google or Qwen by Alibaba (Apache 2.0).</Text>
          <Quiet text="Remove it from this phone" onPress={removeBrain} />
        </> : <View>
          <Text style={quiet(colors)}>{step === 'failed' ? why : `One download of ${sizeOfBrain} GB, best over Wi-Fi. Then I understand whole sentences, free and without limits.`}</Text>
          <Progress text={STEPS[step]} part={part} testing={step === 'check'} />
          {!STEPS[step] && <BigButton text={step === 'failed' ? 'Try again' : 'Get the free brain'} onPress={getBrain} />}
        </View>}
    </Fold>
  );
}
