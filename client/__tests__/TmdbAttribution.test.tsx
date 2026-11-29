jest.mock('expo-linking', () => ({ openURL: jest.fn(() => Promise.resolve(true)) }));

import * as Linking from 'expo-linking';
import { fireEvent, render, screen } from '@testing-library/react-native';
import { TMDB_ATTRIBUTION, TMDB_URL, TmdbAttribution, TmdbLogo } from '../components/TmdbAttribution';

const openURL = Linking.openURL as jest.Mock;

beforeEach(() => openURL.mockClear());

describe('TmdbAttribution', () => {
  it('shows the TMDB logo and the required notice', async () => {
    await render(<TmdbAttribution />);
    expect(screen.getByTestId('tmdb-logo')).toBeOnTheScreen();
    expect(screen.getByText(TMDB_ATTRIBUTION)).toBeOnTheScreen();
    expect(TMDB_ATTRIBUTION).toBe('This product uses the TMDB API but is not endorsed or certified by TMDB.');
  });

  it('links the logo to themoviedb.org', async () => {
    await render(<TmdbAttribution />);
    await fireEvent.press(screen.getByRole('link', { name: 'TMDB, The Movie Database' }));
    expect(openURL).toHaveBeenCalledWith(TMDB_URL);
    expect(TMDB_URL).toBe('https://www.themoviedb.org');
  });

  it('keeps the logo small and in its own proportions', async () => {
    await render(<TmdbLogo height={16} />);
    const style = screen.getByTestId('tmdb-logo').props.style as { height: number; width: number };
    expect(style.height).toBe(16);
    expect(style.width / style.height).toBeCloseTo(555 / 72);
  });

  it('a failed link open is swallowed, not thrown', async () => {
    openURL.mockRejectedValueOnce(new Error('no browser'));
    await render(<TmdbLogo />);
    await fireEvent.press(screen.getByRole('link', { name: 'TMDB, The Movie Database' }));
    expect(openURL).toHaveBeenCalled();
  });
});
