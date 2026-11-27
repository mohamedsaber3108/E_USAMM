import { describe, it, expect, vi } from 'vitest';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import CodeSandbox from './CodeSandbox';

const mockPost = vi.fn();

vi.mock('@/api/client', () => ({
  default: { post: (...args: unknown[]) => mockPost(...args) },
}));

vi.mock('react-i18next', () => ({
  useTranslation: () => ({
    t: (key: string) => key,
    i18n: { language: 'en' },
  }),
}));

vi.mock('@monaco-editor/react', () => ({
  default: () => <div data-testid="editor" />,
}));

describe('CodeSandbox', () => {
  it('shows the sandboxOff notice as an alert and disables Run after a 403', async () => {
    mockPost.mockRejectedValue({ response: { status: 403 } });
    render(<CodeSandbox />);

    const run = screen.getByRole('button', { name: /Run/ });
    expect(run).not.toBeDisabled();
    fireEvent.click(run);

    const alert = await screen.findByRole('alert');
    expect(alert).toHaveTextContent('common.sandboxOff');
    expect(alert).toHaveAttribute('dir', 'auto');

    await waitFor(() => expect(screen.getByRole('button', { name: /Run/ })).toBeDisabled());
    expect(screen.getByRole('button', { name: /Run/ })).toHaveAttribute('aria-disabled', 'true');
    expect(mockPost).toHaveBeenCalledTimes(1);
  });
});
