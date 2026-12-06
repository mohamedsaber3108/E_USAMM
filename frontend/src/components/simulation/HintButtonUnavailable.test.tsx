import { describe, it, expect, vi } from 'vitest';
import { render, screen, fireEvent } from '@testing-library/react';
import HintButton from './HintButton';

const post = vi.fn();

vi.mock('react-i18next', () => ({
  useTranslation: () => ({ t: (key: string) => key, i18n: { language: 'en' } }),
}));

// No network: the API client is mocked.
vi.mock('../../api/client', () => ({ default: { post: (...a: unknown[]) => post(...a) } }));

describe('HintButton when the AI is unavailable (503 ai_unavailable)', () => {
  it('shows the translated message, not the raw fallback text', async () => {
    post.mockRejectedValueOnce({ response: { status: 503, data: { code: 'ai_unavailable', detail: 'x' } } });
    render(<HintButton sessionId={1} taskId={2} />);
    fireEvent.click(screen.getByRole('button', { name: /hint\.title/ }));
    fireEvent.click(await screen.findByText(/hint\.subtle$/));

    expect(await screen.findByText('common.aiUnavailable')).toBeDefined();
    expect(screen.queryByText(/Unable to generate hint/)).toBeNull();
  });
});
