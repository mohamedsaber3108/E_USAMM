import { describe, it, expect, vi } from 'vitest';
import { render, screen } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { HelmetProvider } from 'react-helmet-async';

import AICoach from './AICoach';
import { aiCoachApi } from '@/api';

vi.mock('@/contexts/AuthContext', () => ({
  useAuth: () => ({ isAuthenticated: false, isLoading: false, user: null }),
}));
vi.mock('react-i18next', async (orig) => ({
  ...((await orig()) as object),
  useTranslation: () => ({ t: (k: string) => k, i18n: { language: 'en' } }),
}));

describe('Masar for a signed-out visitor (E0-3)', () => {
  it('shows a sign-in prompt and never calls the chat API', () => {
    const history = vi.spyOn(aiCoachApi, 'getHistory');
    render(
      <HelmetProvider>
        <MemoryRouter>
          <AICoach />
        </MemoryRouter>
      </HelmetProvider>,
    );
    expect(screen.getByTestId('masar-sign-in')).toBeTruthy();
    expect(screen.getByRole('link', { name: 'masarGuest.signIn' }).getAttribute('href')).toBe('/login?redirect=/ai-coach');
    expect(screen.queryByText('aiCoach.errorMessage')).toBeNull();
    expect(history).not.toHaveBeenCalled();
  });
});
