import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter } from 'react-router-dom';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import type { Challenge, CompleteResponse, StartResponse, TodayResponse, UserChallenge } from '../api/types';
import { I18nProvider } from '../i18n';
import ChallengePage from '../pages/Challenge';

const apiMocks = vi.hoisted(() => ({
  todayChallenge: vi.fn(),
  challengeHistory: vi.fn(),
  startChallenge: vi.fn(),
  completeChallenge: vi.fn(),
}));

vi.mock('../api/client', async () => {
  const actual = await vi.importActual<typeof import('../api/client')>('../api/client');
  return { ...actual, api: apiMocks };
});

const challenge: Challenge = {
  id: 4,
  day: 4,
  level: 1,
  category: 'social',
  title: 'Ask a classmate for a pen',
  description: 'Borrow a pen from someone sitting near you and say thank you.',
  points: 15,
  easier_id: 1,
};

const assigned: UserChallenge = {
  id: 10,
  challenge_id: 4,
  challenge,
  assigned_date: '2026-12-15',
  status: 'assigned',
  fear_before: null,
  fear_after: null,
  note: null,
  completed_at: null,
};

const todayResponse: TodayResponse = {
  challenge: assigned,
  easier_suggestion: null,
  skip_offer: false,
  skip_suggestion: null,
  message: null,
};

function renderPage() {
  return render(
    <MemoryRouter initialEntries={['/challenge']}>
      <I18nProvider>
        <ChallengePage />
      </I18nProvider>
    </MemoryRouter>
  );
}

describe('Challenge flow', () => {
  beforeEach(() => {
    vi.clearAllMocks();
    apiMocks.todayChallenge.mockResolvedValue(todayResponse);
    apiMocks.challengeHistory.mockResolvedValue([]);
  });

  it('loads today\'s challenge, starts it, and completes it with points', async () => {
    const user = userEvent.setup();
    const started: StartResponse = {
      challenge: { ...assigned, status: 'active', fear_before: 5 },
      easier_suggestion: null,
      message: null,
    };
    const completed: CompleteResponse = {
      challenge: { ...assigned, status: 'completed', fear_before: 5, fear_after: 3, note: 'It was fine.' },
      points_awarded: 20,
      total_points: 20,
      streak: {
        current: 1,
        longest: 1,
        total_points: 20,
        last_active_date: '2026-12-15',
        freeze_available: true,
      },
      message: null,
    };
    apiMocks.startChallenge.mockResolvedValue(started);
    apiMocks.completeChallenge.mockResolvedValue(completed);

    renderPage();

    expect(await screen.findByRole('heading', { name: 'Ask a classmate for a pen' })).toBeInTheDocument();
    expect(screen.getByText(/Borrow a pen/)).toBeInTheDocument();
    expect(screen.getByText(/Day 4/)).toBeInTheDocument();

    const fearBefore = screen.getByLabelText('How scary does this feel right now?');
    expect(fearBefore).toHaveValue('5');
    await user.click(screen.getByRole('button', { name: 'I will do it' }));

    expect(await screen.findByRole('heading', { name: 'Now do it in real life' })).toBeInTheDocument();
    expect(apiMocks.startChallenge).toHaveBeenCalledWith(4, 5, false);
    expect(screen.getByText('Before you started, you rated your fear 5 out of 10.')).toBeInTheDocument();

    const fearAfter = screen.getByLabelText('After doing it, how scary does it feel now?');
    await user.click(screen.getByRole('button', { name: 'Mark as done' }));

    await waitFor(() => expect(apiMocks.completeChallenge).toHaveBeenCalledWith(4, 5, undefined));
    expect(await screen.findByRole('heading', { name: 'You did it!' })).toBeInTheDocument();
    expect(screen.getByText('+20 points')).toBeInTheDocument();
    expect(screen.getByText('Includes +5 for facing it with less fear.')).toBeInTheDocument();
    expect(screen.getByText('Total points: 20')).toBeInTheDocument();
    expect(screen.getByText('Your fear went from 5 to 3. That is courage.')).toBeInTheDocument();
    expect(screen.queryByLabelText('After doing it, how scary does it feel now?')).not.toBeInTheDocument();
    expect(fearAfter).not.toBeInTheDocument();
  });

  it('accepts a skip-ahead offer and shows the harder challenge', async () => {
    const user = userEvent.setup();
    const harder: Challenge = {
      id: 7,
      day: 7,
      level: 2,
      category: 'speaking',
      title: 'Ask one question in class',
      description: 'Raise your hand and ask one short question.',
      points: 15,
      easier_id: 5,
    };
    const skippedAssigned: UserChallenge = {
      ...assigned,
      id: 12,
      challenge_id: harder.id,
      challenge: harder,
      status: 'assigned',
    };
    apiMocks.todayChallenge.mockResolvedValueOnce({
      ...todayResponse,
      skip_offer: true,
      skip_suggestion: harder,
    } satisfies TodayResponse);
    apiMocks.todayChallenge.mockResolvedValueOnce({
      challenge: skippedAssigned,
      easier_suggestion: null,
      skip_offer: false,
      skip_suggestion: null,
      message: 'skip_accepted',
    } satisfies TodayResponse);

    renderPage();

    expect(await screen.findByText('You are ready for a bigger step')).toBeInTheDocument();
    expect(screen.getByText(/Day 7: Ask one question in class/)).toBeInTheDocument();
    await user.click(screen.getByRole('button', { name: 'Skip ahead to day 7' }));

    expect(await screen.findByRole('heading', { name: 'Ask one question in class' })).toBeInTheDocument();
    expect(apiMocks.todayChallenge).toHaveBeenLastCalledWith(true);
    expect(screen.queryByText('You are ready for a bigger step')).not.toBeInTheDocument();
  });
});
