import { Pressable, Text, View } from 'react-native';
import { heading, type Chunky } from './theme';

type Props = { text: string; color: Chunky; onPress: () => void };

export function ChunkyButton({ text, color, onPress }: Props) {
  return (
    <Pressable onPress={onPress} accessibilityRole="button">
      {({ pressed }) => (
        <View style={{ backgroundColor: color.edge, borderRadius: 18 }}>
          <View style={{
            backgroundColor: color.face,
            borderRadius: 18,
            paddingHorizontal: 28,
            paddingVertical: 16,
            transform: [{ translateY: pressed ? 0 : -5 }],
          }}>
            <Text style={{ color: color.ink, fontFamily: heading,
                           fontSize: 22, textAlign: 'center' }}>
              {text}
            </Text>
          </View>
        </View>
      )}
    </Pressable>
  );
}
