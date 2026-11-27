import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen, waitFor } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import AICoach from './AICoach';

const sendMessage = vi.fn();
const getHistory = vi.fn();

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
    clearHistory: vi.fn(() => Promise.resolve({})),
  },
}));

describe('AICoach history (T-05d)', () => {
  beforeEach(() => {
    sendMessage.mockReset();
    getHistory.mockReset();
    localStorage.clear();
  });

  it('shows the history stored on the server and drops the old browser copy', async () => {
    localStorage.setItem('ai-coach-messages', JSON.stringify([{ role: 'user', content: 'OLD LOCAL' }]));
    getHistory.mockResolvedValue({
      data: { messages: [{ role: 'assistant', content: 'From the server', timestamp: new Date().toISOString() }] },
    });
    render(
      <MemoryRouter>
        <AICoach />
      </MemoryRouter>
    );
    await screen.findByText('From the server');
    expect(screen.queryByText('OLD LOCAL')).toBeNull();
    await waitFor(() => expect(localStorage.getItem('ai-coach-messages')).toBeNull());
  });
});
