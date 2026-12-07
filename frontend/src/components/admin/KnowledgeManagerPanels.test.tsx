import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import en from '@/i18n/en.json';
import ar from '@/i18n/ar.json';
import KnowledgeManagerPanels from './KnowledgeManagerPanels';

// eslint-disable-next-line @typescript-eslint/no-explicit-any
type Any = any;

const mocks = vi.hoisted(() => ({ get: vi.fn(), lang: 'en' }));

const fakeT = (key: string, opts?: Record<string, unknown>) => {
  let text: Any = mocks.lang === 'ar' ? ar : en;
  for (const part of key.split('.')) text = text?.[part];
  if (typeof text !== 'string') return key;
  return Object.entries(opts ?? {}).reduce((s, [k, v]) => s.replace(`{{${k}}}`, String(v)), text);
};

vi.mock('react-i18next', () => ({
  useTranslation: () => ({ t: fakeT, i18n: { language: mocks.lang } }),
}));
vi.mock('@/api/client', () => ({ default: { get: mocks.get } }));

function renderPanels() {
  const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return render(
    <QueryClientProvider client={qc}>
      <KnowledgeManagerPanels />
    </QueryClientProvider>,
  );
}

const route = (map: Record<string, Any>) =>
  mocks.get.mockImplementation(async (url: string) => {
    if (!(url in map)) throw new Error('unexpected ' + url);
    const v = map[url];
    if (v instanceof Error) throw v;
    return { data: v };
  });

const RQ = '/knowledge/kb-manager/rights-queue/';
const CH = '/knowledge/kb-manager/chunks/';
const TR = '/knowledge/kb-manager/test-retrieval/';

beforeEach(() => {
  mocks.lang = 'en';
  mocks.get.mockReset();
});

describe('KnowledgeManagerPanels', () => {
  it('renders three panels and the rights rows', async () => {
    route({ [RQ]: { results: [{ id: 1, title: 'AWS Docs', allowed_use: 'metadata_only' }] } });
    renderPanels();
    expect(screen.getByText('Rights queue')).toBeTruthy();
    expect(screen.getByText('Chunk preview')).toBeTruthy();
    expect(screen.getByText('Test retrieval')).toBeTruthy();
    expect(await screen.findByText('AWS Docs')).toBeTruthy();
    expect(screen.getByText('metadata_only')).toBeTruthy();
  });

  it('shows empty states and does not crash on empty lists or a missing results key', async () => {
    route({ [RQ]: { results: [] }, [CH]: {}, [TR]: { results: [] } });
    renderPanels();
    expect(await screen.findByText(en.adminKnowledge.rightsEmpty)).toBeTruthy();

    fireEvent.change(screen.getByLabelText('Document number'), { target: { value: '4' } });
    fireEvent.click(screen.getByText('Load'));
    expect(await screen.findByText(en.adminKnowledge.chunksEmpty)).toBeTruthy();

    fireEvent.change(screen.getByLabelText('Search words'), { target: { value: 'nothing' } });
    fireEvent.click(screen.getByText('Run'));
    expect(await screen.findByText(en.adminKnowledge.retrievalEmpty)).toBeTruthy();
  });

  it('shows an error line when an endpoint fails', async () => {
    route({ [RQ]: new Error('403') });
    renderPanels();
    expect(await screen.findByRole('alert')).toBeTruthy();
  });

  it('pages chunks', async () => {
    mocks.get.mockImplementation(async (url: string, cfg?: Any) => {
      if (url === RQ) return { data: { results: [] } };
      const page = cfg?.params?.page ?? 1;
      return { data: { page, num_pages: 2, results: [{ id: page, order: page, heading_path: 'H', text: `body ${page}` }] } };
    });
    renderPanels();
    fireEvent.change(screen.getByLabelText('Document number'), { target: { value: '9' } });
    fireEvent.click(screen.getByText('Load'));
    expect(await screen.findByText('body 1')).toBeTruthy();
    expect(screen.getByText('Page 1 of 2')).toBeTruthy();
    fireEvent.click(screen.getByText('Next'));
    expect(await screen.findByText('body 2')).toBeTruthy();
    expect((screen.getByText('Next') as HTMLButtonElement).disabled).toBe(true);
  });

  it('ignores a non-numeric document number', async () => {
    route({ [RQ]: { results: [] } });
    renderPanels();
    fireEvent.change(screen.getByLabelText('Document number'), { target: { value: 'abc' } });
    fireEvent.click(screen.getByText('Load'));
    await waitFor(() => expect(mocks.get).toHaveBeenCalledTimes(1));
  });

  it('lists ranked chunk ids', async () => {
    route({ [RQ]: { results: [] }, [TR]: { results: [{ chunk_id: 7, score: 0.5 }, { chunk_id: 3, score: 0.2 }] } });
    renderPanels();
    fireEvent.change(screen.getByLabelText('Search words'), { target: { value: 'buckets' } });
    fireEvent.click(screen.getByText('Run'));
    const items = await screen.findAllByRole('listitem');
    expect(items.map((i) => i.textContent)).toEqual(['Chunk 7 · Score 0.5', 'Chunk 3 · Score 0.2']);
  });

  it('renders Arabic strings', async () => {
    mocks.lang = 'ar';
    route({ [RQ]: { results: [{ id: 1, title: 'E', title_ar: 'مصدر', allowed_use: 'x' }] } });
    renderPanels();
    expect(screen.getByText(ar.adminKnowledge.rightsTitle)).toBeTruthy();
    expect(screen.getByText(ar.adminKnowledge.chunksTitle)).toBeTruthy();
    expect(screen.getByText(ar.adminKnowledge.retrievalTitle)).toBeTruthy();
    expect(await screen.findByText('مصدر')).toBeTruthy();
  });

  it('en and ar have the same keys and ar has no English letters', () => {
    const e = en.adminKnowledge as Record<string, string>;
    const a = ar.adminKnowledge as Record<string, string>;
    expect(Object.keys(a).sort()).toEqual(Object.keys(e).sort());
    for (const v of Object.values(a)) expect(v.replace(/\{\{\w+\}\}/g, '')).not.toMatch(/[A-Za-z]/);
  });
});
