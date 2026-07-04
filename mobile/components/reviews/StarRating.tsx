import { Star } from 'lucide-react-native';
import { Pressable, View } from 'react-native';

import { colors, spacing } from '../../theme/tokens';

export function StarRating({
  value,
  onChange,
  size = 28,
}: {
  value: number;
  onChange?: (value: number) => void;
  size?: number;
}) {
  return (
    <View style={{ flexDirection: 'row', gap: spacing[1] }}>
      {[1, 2, 3, 4, 5].map((star) => (
        <Pressable key={star} onPress={() => onChange?.(star)} disabled={!onChange}>
          <Star
            size={size}
            color={colors.accent500}
            fill={star <= value ? colors.accent500 : 'transparent'}
          />
        </Pressable>
      ))}
    </View>
  );
}
