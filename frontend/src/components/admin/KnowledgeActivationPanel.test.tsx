import { render, screen } from '@testing-library/react';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { describe, expect, it, vi } from 'vitest';

const get = vi.fn();
vi.mock('@/api/client', () => ({ default: { get: (...a: unknown[]) => get(...a) } }));
vi.mock('react-i18next', () => ({ useTranslation: () => ({ t: (k: string) => k, i18n: { language: 'en' } }) }));

import KnowledgeActivationPanel from './KnowledgeActivationPanel';

function renderPanel() {
  const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return render(
    <QueryClientProvider client={qc}>
      <KnowledgeActivationPanel />
    </QueryClientProvider>,
  );
}

describe('KnowledgeActivationPanel', () => {
  it('shows flag OFF and a failing check', async () => {
    get.mockResolvedValue({
      data: { flag_enabled: false, ready: false, checks: [{ id: 'revoked', ok: false, count: 2 }] },
    });
    renderPanel();
    expect((await screen.findByTestId('activation-flag')).textContent).toContain('activationFlagOff');
    expect(screen.getByTestId('activation-revoked').textContent).toContain('activationFail');
    expect(get).toHaveBeenCalledWith('/knowledge/kb-manager/activation-check/');
  });

  it('shows flag ON and ready', async () => {
    get.mockResolvedValue({
      data: { flag_enabled: true, ready: true, checks: [{ id: 'revoked', ok: true, count: 0 }] },
    });
    renderPanel();
    expect((await screen.findByTestId('activation-flag')).textContent).toContain('activationFlagOn');
    expect(screen.getByTestId('activation-flag').textContent).toContain('activationReady');
  });

  it('shows an error when the call fails', async () => {
    get.mockRejectedValue(new Error('x'));
    renderPanel();
    expect(await screen.findByRole('alert')).toBeTruthy();
  });
});
