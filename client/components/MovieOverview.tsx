import { useState } from 'react';
import { Pressable, Text, View } from 'react-native';
import { Body } from './ui';

/** Roughly how many characters fit on one line of a card; used to decide whether "More" is needed. */
const CHARS_PER_LINE = 40;

type Props = {
  /** TMDB's plot summary; nothing is rendered when it is missing. */
  text: string | null | undefined;
  /** The movie's title, for the toggle's spoken label. */
  title: string;
  /** Lines shown before "More". */
  lines?: number;
  /** False on cards that don't take input yet (the swipe card peeking behind the top one). */
  interactive?: boolean;
  testID?: string;
  className?: string;
};

/**
 * What a movie is about, clamped to a few lines with a More / Less toggle when it's longer. Whether
 * it overflows is judged by length rather than measured: `onTextLayout` line counts are not
 * reported on web.
 */
export function MovieOverview({ text, title, lines = 3, interactive = true, testID, className = '' }: Props) {
  const [expanded, setExpanded] = useState(false);
  const summary = text?.trim();
  if (!summary) return null;
  const long = summary.length > CHARS_PER_LINE * lines;

  return (
    <View className={`gap-1 ${className}`}>
      <Body testID={testID} muted className="text-sm leading-5" numberOfLines={expanded || !long ? undefined : lines}>
        {summary}
      </Body>
      {long ? (
        <Pressable
          testID={testID ? `${testID}-toggle` : undefined}
          accessibilityRole="button"
          accessibilityLabel={expanded ? `Show less of the summary of ${title}` : `Show full summary of ${title}`}
          accessibilityState={{ expanded }}
          disabled={!interactive}
          hitSlop={8}
          onPress={() => setExpanded((e) => !e)}
          className="self-start active:opacity-70"
        >
          <Text className="font-body-bold text-xs text-accent-ink">{expanded ? 'Less' : 'More'}</Text>
        </Pressable>
      ) : null}
    </View>
  );
}
