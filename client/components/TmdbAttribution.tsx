import { Image, Pressable, View } from 'react-native';
import * as Linking from 'expo-linking';
import { Body } from './ui';

export const TMDB_ATTRIBUTION = 'This product uses the TMDB API but is not endorsed or certified by TMDB.';
export const TMDB_URL = 'https://www.themoviedb.org';

/** TMDB's official logo (assets/tmdb/tmdb-logo.svg, unmodified; the PNG is rendered from it). */
const LOGO = require('../assets/tmdb/tmdb-logo.png') as number;
const LOGO_ASPECT = 555 / 72;

export function openTmdb(): void {
  void Linking.openURL(TMDB_URL).catch(() => undefined);
}

/** TMDB's logo, linking to themoviedb.org. Kept small: TMDB's branding must never look like ours. */
export function TmdbLogo({ height = 12 }: { height?: number }) {
  return (
    <Pressable
      accessibilityRole="link"
      accessibilityLabel="TMDB, The Movie Database"
      accessibilityHint="Opens themoviedb.org"
      onPress={openTmdb}
      hitSlop={8}
      className="active:opacity-70"
    >
      <Image
        testID="tmdb-logo"
        source={LOGO}
        resizeMode="contain"
        accessibilityIgnoresInvertColors
        style={{ height, width: height * LOGO_ASPECT }}
      />
    </Pressable>
  );
}

/** Required by TMDB's terms wherever their data is shown: logo (linked) + notice. */
export function TmdbAttribution() {
  return (
    <View className="items-center gap-2 px-2 pb-4 pt-6">
      <TmdbLogo />
      <Body muted className="text-center text-xs">
        {TMDB_ATTRIBUTION}
      </Body>
    </View>
  );
}
