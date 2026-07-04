import { Text as RNText, type TextProps } from 'react-native';

import { typography } from '../../theme/tokens';

type Variant = keyof typeof typography;

type Props = TextProps & { variant?: Variant };

export function Text({ variant = 'body', style, ...rest }: Props) {
  return <RNText style={[typography[variant], style]} {...rest} />;
}
