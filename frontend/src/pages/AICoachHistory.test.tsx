import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen, waitFor, fireEvent } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import AICoach from './AICoach';
vi.mock('@/contexts/AuthContext', () => ({
  useAuth: () => ({ isAuthenticated: true, isLoading: false, user: { id: 1, email: 'l@example.com' } }),
}));


const sendMessage = vi.fn();
const getHistory = vi.fn();
const clearHistory = vi.fn();

vi.mock('react-i18next', () => ({
  useTranslation: () => ({ t: (key: string) => key, i18n: { language: 'en' } }),
}));
vi.mock('@/components/SEO', () => ({ default: () => null }));
vi.mock('@/components/MasarCharacterFull', () => ({ MasarCharacterFull: () => null }));
vi.mock('@/api', () => ({
  aiCoachApi: {
    sendMessage: (...a: unknown[]) => sendMessage(...a),
    suggestionClick: vi.fn(() => Promise.resolve()),
    getHistory: () => getHistory(),
    clearHistory: () => clearHistory(),
  },
}));

const stored = [{ role: 'assistant', content: 'From the server', timestamp: new Date().toISOString() }];

const renderPage = () =>
  render(
    <MemoryRouter>
      <AICoach />
    </MemoryRouter>
  );

describe('AICoach history (T-05d)', () => {
  beforeEach(() => {
    sendMessage.mockReset();
    getHistory.mockReset();
    clearHistory.mockReset();
    localStorage.clear();
  });

  it('shows the server history, then drops the old browser copy', async () => {
    localStorage.setItem('ai-coach-messages', JSON.stringify([{ role: 'user', content: 'OLD LOCAL' }]));
    getHistory.mockResolvedValue({ data: { messages: stored } });
    renderPage();
    await screen.findByText('From the server');
    expect(screen.queryByText('OLD LOCAL')).toBeNull();
    await waitFor(() => expect(localStorage.getItem('ai-coach-messages')).toBeNull());
    expect(screen.getByText('aiCoach.savedNotice')).toBeDefined();
  });

  it('keeps the old browser copy when the server load fails', async () => {
    localStorage.setItem('ai-coach-messages', '[]');
    getHistory.mockRejectedValue(new Error('down'));
    renderPage();
    await waitFor(() => expect(getHistory).toHaveBeenCalled());
    expect(localStorage.getItem('ai-coach-messages')).toBe('[]');
  });

  it('New chat clears the screen only after the server delete works', async () => {
    getHistory.mockResolvedValue({ data: { messages: stored } });
    clearHistory.mockResolvedValue({});
    renderPage();
    fireEvent.click(await screen.findByRole('button', { name: 'aiCoach.newChat' }));
    await waitFor(() => expect(screen.queryByText('From the server')).toBeNull());
    expect(clearHistory).toHaveBeenCalledTimes(1);
  });

  it('New chat keeps the chat and shows an error when the delete fails', async () => {
    getHistory.mockResolvedValue({ data: { messages: stored } });
    clearHistory.mockRejectedValue(new Error('down'));
    renderPage();
    fireEvent.click(await screen.findByRole('button', { name: 'aiCoach.newChat' }));
    expect((await screen.findByRole('alert')).textContent).toContain('aiCoach.deleteFailed');
    expect(screen.getByText('From the server')).toBeDefined();
  });
});
