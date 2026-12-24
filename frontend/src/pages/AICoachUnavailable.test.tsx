import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import AICoach from './AICoach';
vi.mock('@/contexts/AuthContext', () => ({
  useAuth: () => ({ isAuthenticated: true, isLoading: false, user: { id: 1, email: 'l@example.com' } }),
}));


const sendMessage = vi.fn();
const getHistory = vi.fn(() => Promise.resolve({ data: { messages: [] } }));

vi.mock('react-i18next', () => ({
  useTranslation: () => ({
    t: (key: string) => key,
    i18n: { language: 'en' },
  }),
}));

vi.mock('@/components/SEO', () => ({ default: () => null }));
vi.mock('@/components/MasarCharacterFull', () => ({ MasarCharacterFull: () => null }));

// All AI calls are mocked: no network.
vi.mock('@/api', () => ({
  aiCoachApi: {
    sendMessage: (...a: unknown[]) => sendMessage(...a),
    suggestionClick: vi.fn(() => Promise.resolve()),
    getHistory: () => getHistory(),
    clearHistory: vi.fn(() => Promise.resolve({})),
  },
}));

const unavailable = () =>
  Promise.reject({ response: { status: 503, data: { code: 'ai_unavailable', detail: 'x' } } });

describe('AICoach when the AI is unavailable (503 ai_unavailable)', () => {
  beforeEach(() => {
    sendMessage.mockReset();
    localStorage.clear();
  });

  it('shows the message, a Retry button and a course catalogue link; focus moves to the message', async () => {
    sendMessage.mockImplementationOnce(unavailable);
    render(
      <MemoryRouter>
        <AICoach />
      </MemoryRouter>
    );
    fireEvent.click(screen.getByText('aiCoach.q1'));

    const alert = await screen.findByRole('alert');
    expect(alert.textContent).toContain('aiCoach.unavailable');
    expect(screen.getByRole('button', { name: 'aiCoach.retry' })).toBeDefined();
    expect(screen.getByRole('link', { name: 'aiCoach.courseFinder' }).getAttribute('href')).toBe('/courses');
    await waitFor(() => expect(document.activeElement).toBe(alert));
  });

  it('Retry sends the same question again and the chat log is an aria-live region', async () => {
    sendMessage.mockImplementationOnce(unavailable);
    sendMessage.mockResolvedValueOnce({ data: { response: 'Hello', suggested_courses: [] } });
    render(
      <MemoryRouter>
        <AICoach />
      </MemoryRouter>
    );
    fireEvent.click(screen.getByText('aiCoach.q1'));
    fireEvent.click(await screen.findByRole('button', { name: 'aiCoach.retry' }));

    await screen.findByText('Hello');
    expect(sendMessage).toHaveBeenCalledTimes(2);
    expect(sendMessage.mock.calls[1][0].message).toBe('aiCoach.q1');
    expect(screen.queryByRole('alert')).toBeNull();
    expect(screen.getByRole('log').getAttribute('aria-live')).toBe('polite');
  });
});
