import { View } from 'react-native';
import Constants from 'expo-constants';
import Ionicons from '@expo/vector-icons/Ionicons';
import { BackButton } from '../../components/BackButton';
import { TMDB_ATTRIBUTION, TmdbLogo, openTmdb } from '../../components/TmdbAttribution';
import { Body, Button, Card, Heading, Label, Screen } from '../../components/ui';
import { useTheme } from '../../theme/useTheme';

/** Settings → About: version and credits (TMDB's logo, notice and link, as its terms require). */
export default function AboutScreen() {
  const { colors } = useTheme();
  const version = Constants.expoConfig?.version;

  return (
    <Screen scroll>
      <View className="mb-6 flex-row items-center gap-3">
        <BackButton fallback="/profile" />
        <Heading size="md">About FilmFuse</Heading>
      </View>

      <Card className="gap-1">
        <Body>Pick a movie together: FilmFuse blends everyone&apos;s taste into one list.</Body>
        {version ? (
          <Body muted className="text-sm">
            Version {version}
          </Body>
        ) : null}
      </Card>

      <View className="mt-8 gap-3">
        <Label>Credits</Label>
        <Card className="gap-4">
          <TmdbLogo height={16} />
          <Body className="text-sm">
            Movie information and images come from TMDB, The Movie Database.
          </Body>
          <Body muted className="text-sm">
            {TMDB_ATTRIBUTION}
          </Body>
          <Button
            title="Visit themoviedb.org"
            variant="secondary"
            icon={<Ionicons name="open-outline" size={18} color={colors.text} />}
            onPress={openTmdb}
          />
        </Card>
      </View>
    </Screen>
  );
}
