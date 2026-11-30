import { fireEvent, render, screen } from '@testing-library/react-native';
import { MovieOverview } from '../components/MovieOverview';

const LONG =
  'A thief who steals corporate secrets through dream-sharing technology is given the inverse task of planting an idea into the mind of a C.E.O., but his tragic past may doom the project and his team to disaster.';

describe('MovieOverview', () => {
  it('renders nothing without a summary', async () => {
    for (const text of [null, undefined, '', '   ']) {
      const { unmount } = await render(<MovieOverview testID="ov" text={text} title="Up" />);
      expect(screen.queryByTestId('ov')).toBeNull();
      await unmount();
    }
  });

  it('shows a short summary in full with no toggle', async () => {
    await render(<MovieOverview testID="ov" text="  A balloon flight.  " title="Up" lines={3} />);
    expect(screen.getByTestId('ov')).toHaveTextContent('A balloon flight.');
    expect(screen.getByTestId('ov').props.numberOfLines).toBeUndefined();
    expect(screen.queryByTestId('ov-toggle')).toBeNull();
  });

  it('clamps a long summary, and More / Less expand and collapse it', async () => {
    await render(<MovieOverview testID="ov" text={LONG} title="Inception" lines={2} />);
    expect(screen.getByTestId('ov')).toHaveTextContent(LONG);
    expect(screen.getByTestId('ov').props.numberOfLines).toBe(2);

    await fireEvent.press(screen.getByRole('button', { name: 'Show full summary of Inception' }));
    expect(screen.getByTestId('ov').props.numberOfLines).toBeUndefined();
    expect(screen.getByTestId('ov-toggle')).toHaveTextContent('Less');
    expect(screen.getByTestId('ov-toggle')).toBeExpanded();

    await fireEvent.press(screen.getByRole('button', { name: 'Show less of the summary of Inception' }));
    expect(screen.getByTestId('ov').props.numberOfLines).toBe(2);
    expect(screen.getByTestId('ov-toggle')).toHaveTextContent('More');
  });

  it('only needs More when the text is longer than the lines can hold', async () => {
    const text = 'x'.repeat(120);
    const { rerender } = await render(<MovieOverview testID="ov" text={text} title="X" lines={3} />);
    expect(screen.queryByTestId('ov-toggle')).toBeNull();
    await rerender(<MovieOverview testID="ov" text={text} title="X" lines={2} />);
    expect(screen.getByTestId('ov-toggle')).toBeOnTheScreen();
  });

  it('the toggle is disabled on a card that is not interactive', async () => {
    await render(<MovieOverview testID="ov" text={LONG} title="Inception" interactive={false} />);
    expect(screen.getByTestId('ov-toggle')).toBeDisabled();
  });
});
