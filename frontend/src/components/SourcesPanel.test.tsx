import { render, screen } from '@testing-library/react';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { describe, expect, it, vi } from 'vitest';

const get = vi.fn();
vi.mock('@/api/client', () => ({ default: { get: (...a: unknown[]) => get(...a) } }));
vi.mock('react-i18next', () => ({
  useTranslation: () => ({ t: (k: string) => k, i18n: { language: 'ar' } }),
}));

import SourcesPanel from './SourcesPanel';

function renderPanel() {
  const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return render(
    <QueryClientProvider client={qc}>
      <SourcesPanel contentType="card" objectId={5} />
    </QueryClientProvider>,
  );
}

describe('SourcesPanel', () => {
  it('shows the Arabic title, the link and the allowed quote', async () => {
    get.mockResolvedValue({
      data: [{ id: 1, source_title: 'Guide', source_title_ar: 'دليل', source_type: 'url', source_url: 'https://e.com', quote: 'ok' }],
    });
    renderPanel();
    expect(await screen.findByText('دليل')).toBeTruthy();
    expect(screen.getByText('ok')).toBeTruthy();
    expect(screen.getByRole('link').getAttribute('href')).toBe('https://e.com');
    expect(get).toHaveBeenCalledWith('/knowledge/citations/for-content/', { params: { content_type: 'card', object_id: 5 } });
  });

  it('renders nothing when the server returns no rows (kill switch off)', async () => {
    get.mockResolvedValue({ data: [] });
    const { container } = renderPanel();
    await vi.waitFor(() => expect(get).toHaveBeenCalled());
    expect(container.querySelector('[data-testid="sources-panel"]')).toBeNull();
  });
});
