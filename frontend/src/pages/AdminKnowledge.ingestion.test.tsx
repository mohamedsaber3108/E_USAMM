import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import en from '@/i18n/en.json';
import ar from '@/i18n/ar.json';
import KnowledgeIngestionPanel from '@/components/admin/KnowledgeIngestionPanel';

// eslint-disable-next-line @typescript-eslint/no-explicit-any
type Any = any;

const mocks = vi.hoisted(() => ({ get: vi.fn(), post: vi.fn(), lang: 'en' }));

const fakeT = (key: string, opts?: Record<string, unknown>) => {
  let text: Any = mocks.lang === 'ar' ? ar : en;
  for (const part of key.split('.')) text = text?.[part];
  if (typeof text !== 'string') return key;
  return Object.entries(opts ?? {}).reduce((s, [k, v]) => s.replace(`{{${k}}}`, String(v)), text);
};

vi.mock('react-i18next', () => ({
  useTranslation: () => ({ t: fakeT, i18n: { language: mocks.lang } }),
}));
vi.mock('@/api/client', () => ({ default: { get: mocks.get, post: mocks.post } }));

const URL_ = '/knowledge/kb-manager/ingest/';

function renderPanel() {
  const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return render(
    <QueryClientProvider client={qc}>
      <KnowledgeIngestionPanel />
    </QueryClientProvider>,
  );
}

beforeEach(() => {
  mocks.lang = 'en';
  mocks.get.mockReset();
  mocks.post.mockReset();
});

describe('KnowledgeIngestionPanel', () => {
  it('shows the status line with counts and the last run', async () => {
    mocks.get.mockResolvedValue({ data: { chunks_active: 12, documents_pending: 2, runs: [{ id: 1, status: 'done' }] } });
    renderPanel();
    const line = await screen.findByText(/Chunks ready: 12/);
    expect(line.textContent).toContain('Documents waiting: 2.');
    expect(line.textContent).toContain('Last run: done');
  });

  it('shows "no run yet" with an empty list', async () => {
    mocks.get.mockResolvedValue({ data: { runs: [] } });
    renderPanel();
    expect((await screen.findByTestId('ingest-status')).textContent).toContain(en.adminKnowledge.ingestNoRun);
  });

  it('starts a run with an empty body and says it started', async () => {
    mocks.get.mockResolvedValue({ data: { runs: [] } });
    mocks.post.mockResolvedValue({ data: { id: 5, status: 'queued' } });
    renderPanel();
    fireEvent.click(screen.getByText(en.adminKnowledge.ingestRun));
    expect(await screen.findByText(en.adminKnowledge.ingestQueued)).toBeTruthy();
    expect(mocks.post).toHaveBeenCalledWith(URL_, {});
  });

  it('dry run sends dry_run and shows counts', async () => {
    mocks.get.mockResolvedValue({ data: { runs: [] } });
    mocks.post.mockResolvedValue({ data: { dry_run: true, report: { documents_chunked: 3, chunks_created: 9 } } });
    renderPanel();
    fireEvent.click(screen.getByText(en.adminKnowledge.ingestDry));
    expect(await screen.findByText(/3 documents, 9 chunks/)).toBeTruthy();
    expect(mocks.post).toHaveBeenCalledWith(URL_, { dry_run: true });
  });

  it('shows an error line when the start fails', async () => {
    mocks.get.mockResolvedValue({ data: { runs: [] } });
    mocks.post.mockRejectedValue(new Error('503'));
    renderPanel();
    fireEvent.click(screen.getByText(en.adminKnowledge.ingestRun));
    expect((await screen.findByRole('alert')).textContent).toBe(en.adminKnowledge.ingestFailed);
  });

  it('shows an error line when the status cannot load', async () => {
    mocks.get.mockRejectedValue(new Error('403'));
    renderPanel();
    await waitFor(() => expect(screen.getByRole('alert')).toBeTruthy());
  });

  it('renders Arabic', async () => {
    mocks.lang = 'ar';
    mocks.get.mockResolvedValue({ data: { runs: [] } });
    renderPanel();
    expect(screen.getByText(ar.adminKnowledge.ingestTitle)).toBeTruthy();
    expect(screen.getByText(ar.adminKnowledge.ingestRun)).toBeTruthy();
  });
});
