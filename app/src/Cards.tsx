// What the assistant shows besides words: questions to tap, a plan to accept, and what it did.
import { useState } from 'react';
import { Pressable, Text, TextInput, View } from 'react-native';
import type { DayPlan, Question } from './api';
import type { Move } from './assistant';
import { Icon } from './Icon';
import { accent, font, onAccent, useChatLook } from './look';
import { quiet, words } from './parts';
import { longDay } from './time';

const useBox = () => {
  const { colors } = useChatLook();
  return { padding: 14, borderRadius: 18, borderWidth: 1, borderColor: colors.rim, backgroundColor: colors.bar } as const;
};

/** One question at a time. I tap an answer, or write my own. */
export function QuestionCard({ questions, answers, send }: { questions: Question[]; answers: string[]; send: (words: string) => void }) {
  const { colors } = useChatLook();
  const box = useBox();
  const [own, setOwn] = useState('');
  const { question, choices } = questions[answers.length];
  const row = { flexDirection: 'row', alignItems: 'center', gap: 12, minHeight: 48, marginTop: 8, paddingHorizontal: 12, borderRadius: 12, borderWidth: 1, borderColor: colors.line, backgroundColor: colors.row } as const;
  const give = (answer: string) => { if (answer.trim()) { setOwn(''); send(answer.trim()); } };
  return (
    <View style={[box, { marginBottom: 10 }]}>
      {answers.map((a, i) => <Text key={i} style={quiet(colors)}>{questions[i].question} <Text style={{ fontFamily: font.strong }}>{a}</Text></Text>)}
      <View accessibilityLiveRegion="polite" style={{ flexDirection: 'row', alignItems: 'baseline', gap: 10 }}>
        <Text style={[words(colors, 17), { flex: 1, fontFamily: font.strong }]}>{question}</Text>
        {questions.length > 1 && <Text style={quiet(colors)}>{answers.length + 1} of {questions.length}</Text>}
      </View>
      {choices.map((choice, i) => (
        <Pressable key={choice} onPress={() => give(choice)} accessibilityRole="button"
          style={({ pressed }) => [row, pressed && { borderColor: accent, backgroundColor: `${accent}38` }]}>
          <Text style={[quiet(colors), { fontFamily: font.strong }]}>{i + 1}</Text>
          <Text style={[words(colors), { flex: 1 }]}>{choice}</Text>
        </Pressable>
      ))}
      <View style={[row, { paddingRight: 4 }]}>
        <TextInput value={own} onChangeText={setOwn} onSubmitEditing={() => give(own)} placeholder="Something else" placeholderTextColor={colors.soft}
          accessibilityLabel="Your own answer" returnKeyType="send" style={{ flex: 1, minHeight: 46, padding: 0, fontFamily: font.normal, fontSize: 15, color: colors.text }} />
        {!!own.trim() && <Pressable onPress={() => give(own)} accessibilityRole="button" accessibilityLabel="Send this answer"
          style={{ width: 40, height: 40, borderRadius: 20, alignItems: 'center', justifyContent: 'center', backgroundColor: accent }}><Icon name="up" color={onAccent} /></Pressable>}
      </View>
    </View>
  );
}

/** A plan that isn't saved yet. The buttons are there only as long as it is the last message. */
export function PlanCard({ plan, send }: { plan: DayPlan[]; send?: (words: string) => void }) {
  const { colors } = useChatLook();
  const box = useBox();
  const button = { flex: 1, minHeight: 48, borderRadius: 24, alignItems: 'center', justifyContent: 'center' } as const;
  return (
    <View style={[box, { marginTop: 8 }]}>
      {plan.map((day, i) => (
        <View key={day.date} style={{ marginTop: i ? 14 : 0 }}>
          <Text style={[words(colors), { fontFamily: font.strong }]}>{longDay(new Date(`${day.date}T12:00`))}</Text>
          {day.blocks.map(b => (
            <View key={b.start} style={{ flexDirection: 'row', gap: 12, paddingVertical: 7, borderBottomWidth: 1, borderBottomColor: colors.line }}>
              <Text style={[quiet(colors), { width: 92, fontVariant: ['tabular-nums'] }]}>{b.start} – {b.end}</Text>
              <Text style={[words(colors, 14), { flex: 1 }]}>{b.title}</Text>
            </View>
          ))}
        </View>
      ))}
      {send && (
        <View style={{ flexDirection: 'row', gap: 10, marginTop: 14 }}>
          <Pressable onPress={() => send('Use this plan')} accessibilityRole="button" style={[button, { backgroundColor: accent }]}>
            <Text style={[words(colors), { fontFamily: font.strong, color: onAccent }]}>Use this plan</Text>
          </Pressable>
          <Pressable onPress={() => send('Change something')} accessibilityRole="button" style={[button, { borderWidth: 1, borderColor: colors.line }]}>
            <Text style={words(colors)}>Change it</Text>
          </Pressable>
        </View>
      )}
    </View>
  );
}

/** What it did for this answer, one line for each step. The last one is still running. */
export function Steps({ steps, working }: { steps?: string[]; working: boolean }) {
  const { colors } = useChatLook();
  if (!steps?.length) return null;
  return (
    <View accessibilityLiveRegion="polite" style={{ marginBottom: 6, paddingVertical: 6, paddingHorizontal: 12, borderRadius: 12, alignSelf: 'flex-start', backgroundColor: colors.bar }}>
      {steps.map((s, i) => (
        <View key={s} style={{ flexDirection: 'row', alignItems: 'center', gap: 8 }}>
          {working && i === steps.length - 1 ? <Text style={[quiet(colors), { width: 14 }]}>…</Text> : <Icon name="check" size={14} color={accent} />}
          <Text style={quiet(colors)}>{s}</Text>
        </View>
      ))}
    </View>
  );
}

/** What looks different now: the old time crossed out, then the new one. */
export function Moves({ moves }: { moves?: Move[] }) {
  const { colors } = useChatLook();
  const box = useBox();
  if (!moves?.length) return null;
  return (
    <View style={[box, { marginTop: 8, paddingVertical: 8 }]}>
      {moves.map(m => (
        <View key={`${m.title}${m.after}`} style={{ flexDirection: 'row', gap: 14, paddingVertical: 4 }}>
          <Text style={[words(colors, 14), { flexShrink: 1, flexGrow: 1 }]}>{m.title}</Text>
          <Text style={words(colors, 14)}>
            {!!m.before && <Text style={{ color: colors.soft, textDecorationLine: 'line-through' }}>{m.before}</Text>}
            <Text style={{ fontFamily: font.strong }}>  {m.after}</Text>
          </Text>
        </View>
      ))}
    </View>
  );
}
