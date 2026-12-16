import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest';
import { render, screen, waitFor } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';

vi.mock('react-i18next', () => ({
  useTranslation: () => ({ t: (_k: string, d?: string) => d ?? _k }),
}));
vi.mock('react-confetti', () => ({ default: () => <div data-testid="confetti" /> }));
vi.mock('../../services/simulationService', () => ({
  simulationService: {
    getResult: vi.fn().mockResolvedValue({
      id: 1,
      session: 1,
      template_title: 'Sim',
      final_score: 90,
      final_grade: 'A',
      strengths: [],
      weaknesses: [],
      recommendations: [],
      decision_patterns: {},
      time_spent_seconds: 60,
      phases_completed: 3,
      hints_used: 0,
      xp_awarded: 10,
      completed_at: '',
    }),
  },
}));

import ResultScreen from './ResultScreen';
import { writeMotionData } from '@/lib/motionData';

function renderScreen() {
  return render(
    <MemoryRouter>
      <ResultScreen sessionId={1} score={90} onRetry={() => {}} onBackToList={() => {}} />
    </MemoryRouter>,
  );
}

describe('WT-40 confetti respects reduce motion', () => {
  beforeEach(() => {
    window.localStorage.clear();
  });
  afterEach(() => {
    vi.unstubAllEnvs();
  });

  it('shows confetti for grade A when the switch is off', async () => {
    vi.stubEnv('VITE_WT_MOTION_DATA', '1');
    renderScreen();
    await waitFor(() => expect(screen.getByTestId('confetti')).toBeTruthy());
  });

  it('shows no confetti when the switch is on', async () => {
    vi.stubEnv('VITE_WT_MOTION_DATA', '1');
    writeMotionData({ reduceMotion: true });
    renderScreen();
    await screen.findByText('Sim');
    expect(screen.queryByTestId('confetti')).toBeNull();
  });
});
