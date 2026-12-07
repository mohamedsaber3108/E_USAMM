import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import en from '@/i18n/en.json';
import ar from '@/i18n/ar.json';
import KnowledgeAssetsPanel from './KnowledgeAssetsPanel';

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

function renderPanel() {
  const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return render(
    <QueryClientProvider client={qc}>
      <KnowledgeAssetsPanel />
    </QueryClientProvider>,
  );
}

const draft = { id: 4, kind: 'misconception', concept_name: 'Supply', concept_name_ar: 'العرض', text: 'Price never moves', text_ar: 'السعر لا يتغير', status: 'draft', citation_count: 0 };

beforeEach(() => {
  mocks.lang = 'en';
  mocks.get.mockReset();
  mocks.post.mockReset();
});

describe('KnowledgeAssetsPanel', () => {
  it('says the feature is off when the server says so', async () => {
    mocks.get.mockResolvedValue({ data: { enabled: false, results: [] } });
    renderPanel();
    expect(await screen.findByText(en.adminKnowledge.assetsOff)).toBeTruthy();
  });

  it('shows an empty state', async () => {
    mocks.get.mockResolvedValue({ data: { enabled: true, results: [] } });
    renderPanel();
    expect(await screen.findByText(en.adminKnowledge.assetsEmpty)).toBeTruthy();
  });

  it('lists a draft and approves it with a POST', async () => {
    mocks.get.mockResolvedValue({ data: { enabled: true, results: [draft] } });
    mocks.post.mockResolvedValue({ data: {} });
    renderPanel();
    expect(await screen.findByText('Price never moves')).toBeTruthy();
    fireEvent.click(screen.getByText('Approve'));
    await waitFor(() =>
      expect(mocks.post).toHaveBeenCalledWith('/knowledge/kb-manager/assets/4/status/', { status: 'approved' }),
    );
  });

  it('hides approve on a retired asset', async () => {
    mocks.get.mockResolvedValue({ data: { enabled: true, results: [{ ...draft, status: 'retired' }] } });
    renderPanel();
    await screen.findByText('Price never moves');
    expect(screen.queryByText('Approve')).toBeNull();
    expect(screen.queryByText('Retire')).toBeNull();
  });

  it('shows the quota shortfalls only when the server sends them', async () => {
    mocks.get.mockResolvedValue({
      data: { enabled: true, results: [], quota: { need: 2, shortfalls: [{ concept: 1, name_en: 'Supply', have: 1, need: 2 }] } },
    });
    renderPanel();
    expect(await screen.findByTestId('asset-quota')).toBeTruthy();
    expect(screen.getByText('Concepts with fewer than 2 approved misconception assets')).toBeTruthy();
  });

  it('shows an error line when loading fails', async () => {
    mocks.get.mockRejectedValue(new Error('403'));
    renderPanel();
    expect(await screen.findByRole('alert')).toBeTruthy();
  });

  it('renders Arabic', async () => {
    mocks.lang = 'ar';
    mocks.get.mockResolvedValue({ data: { enabled: true, results: [draft] } });
    renderPanel();
    expect(screen.getByText(ar.adminKnowledge.assetsTitle)).toBeTruthy();
    expect(await screen.findByText('السعر لا يتغير')).toBeTruthy();
    expect(screen.getByText(ar.adminKnowledge.assetApprove)).toBeTruthy();
  });
});
