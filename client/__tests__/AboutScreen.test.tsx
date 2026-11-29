jest.mock('expo-router', () => require('../test-utils/router').expoRouterMock);
jest.mock('expo-linking', () => ({ openURL: jest.fn(() => Promise.resolve(true)) }));
jest.mock('expo-constants', () => ({ __esModule: true, default: { expoConfig: { version: '9.8.7' } } }));

import * as Linking from 'expo-linking';
import { fireEvent, render, screen } from '@testing-library/react-native';
import AboutScreen from '../app/settings/about';
import { TMDB_ATTRIBUTION, TMDB_URL } from '../components/TmdbAttribution';
import { routerState } from '../test-utils/router';

const openURL = Linking.openURL as jest.Mock;

beforeEach(() => {
  routerState.reset();
  openURL.mockClear();
});

describe('AboutScreen', () => {
  it('shows the version and the TMDB credit (logo + notice)', async () => {
    await render(<AboutScreen />);
    expect(screen.getByRole('header', { name: 'About FilmFuse' })).toBeOnTheScreen();
    expect(screen.getByText('Version 9.8.7')).toBeOnTheScreen();
    expect(screen.getByText('Credits')).toBeOnTheScreen();
    expect(screen.getByTestId('tmdb-logo')).toBeOnTheScreen();
    expect(screen.getByText(TMDB_ATTRIBUTION)).toBeOnTheScreen();
  });

  it('links to themoviedb.org from the button and the logo', async () => {
    await render(<AboutScreen />);
    await fireEvent.press(screen.getByRole('button', { name: 'Visit themoviedb.org' }));
    await fireEvent.press(screen.getByRole('link', { name: 'TMDB, The Movie Database' }));
    expect(openURL).toHaveBeenCalledTimes(2);
    expect(openURL).toHaveBeenCalledWith(TMDB_URL);
  });
});
