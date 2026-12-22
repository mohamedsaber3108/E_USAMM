import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen, waitFor, fireEvent } from '@testing-library/react';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { MemoryRouter, Route, Routes } from 'react-router-dom';
import en from '@/i18n/modules/ink-c2.en.json';
import ar from '@/i18n/modules/ink-c2.ar.json';
import client from '@/api/client';
import InkStoryPage from './InkStoryPage';
import AdminInkStories from './AdminInkStories';

let lang = 'en';
vi.mock('react-i18next', () => ({
  initReactI18next: { type: '3rdParty', init: () => {} },
  useTranslation: () => ({
    t: (key: string) => {
      const v = key.split('.').reduce<unknown>((o, k) => (o as Record<string, unknown>)?.[k], lang === 'ar' ? ar : en);
      return typeof v === 'string' ? v : key;
    },
    i18n: { language: lang },
  }),
}));
vi.mock('@/api/client', () => ({ default: { get: vi.fn(), post: vi.fn() } }));
vi.mock('@/components/SEO', () => ({ default: () => null }));
vi.mock('@/components/ink-story', () => ({
  InkPlayer: ({ storyUrl }: { storyUrl: string }) => <div data-testid="ink-player-stub">{storyUrl}</div>,
}));
vi.mock('@/components/admin/AdminShared', () => ({
  useAdminGuard: () => ({ user: { is_staff: true }, isLoading: false, isAdmin: true }),
  AdminPageHeader: ({ title }: { title: string }) => <h1>{title}</h1>,
  AdminLoadingSkeleton: () => <div>loading</div>,
}));

const qc = () => new QueryClient({ defaultOptions: { queries: { retry: false } } });
const mountLearner = () =>
  render(
    <QueryClientProvider client={qc()}>
      <MemoryRouter initialEntries={['/stories/5']}>
        <Routes><Route path="/stories/:id" element={<InkStoryPage />} /></Routes>
      </MemoryRouter>
    </QueryClientProvider>,
  );
const mountAdmin = () =>
  render(
    <QueryClientProvider client={qc()}>
      <MemoryRouter><AdminInkStories /></MemoryRouter>
    </QueryClientProvider>,
  );

beforeEach(() => {
  lang = 'en';
  vi.mocked(client.get).mockReset();
  vi.mocked(client.post).mockReset();
  URL.createObjectURL = vi.fn(() => 'blob:story');
  URL.revokeObjectURL = vi.fn();
});

describe('InkStoryPage', () => {
  it('renders the player with the story when it loads', async () => {
    vi.mocked(client.get).mockResolvedValue({ data: { id: 5, title: 'Tale', status: 'published', compiled_json: { inkVersion: 21 } } });
    mountLearner();
    expect(await screen.findByTestId('ink-player-stub')).toHaveTextContent('blob:story');
    expect(screen.getByText('Tale')).toBeInTheDocument();
  });

  it('shows the plain notice in Arabic when the flag is off (404)', async () => {
    lang = 'ar';
    vi.mocked(client.get).mockRejectedValue({ response: { status: 404 } });
    mountLearner();
    expect(await screen.findByText(ar.inkStory.unavailableTitle)).toBeInTheDocument();
    expect(screen.queryByTestId('ink-player-stub')).toBeNull();
  });
});

describe('AdminInkStories', () => {
  it('shows the notice when the flag is off (404)', async () => {
    vi.mocked(client.get).mockRejectedValue({ response: { status: 404 } });
    mountAdmin();
    expect(await screen.findByText(en.adminInkStory.unavailableTitle)).toBeInTheDocument();
  });

  it('imports a draft and shows the server error text for bad JSON', async () => {
    vi.mocked(client.get).mockResolvedValue({ data: [{ id: 1, title: 'One', status: 'draft' }] });
    vi.mocked(client.post).mockRejectedValueOnce({ response: { status: 400, data: { code: 'bad_json' } } });
    mountAdmin();
    expect(await screen.findByText('One')).toBeInTheDocument();
    fireEvent.change(screen.getByLabelText(en.adminInkStory.titleLabel), { target: { value: 'New' } });
    fireEvent.change(screen.getByLabelText(en.adminInkStory.jsonLabel), { target: { value: '{bad' } });
    fireEvent.click(screen.getByText(en.adminInkStory.import));
    expect(await screen.findByText(en.adminInkStory.errors.bad_json)).toBeInTheDocument();
    expect(client.post).toHaveBeenCalledWith('/admin/ink-stories/', { title: 'New', compiled_json: '{bad' });
  });

  it('publishes a draft', async () => {
    vi.mocked(client.get).mockResolvedValue({ data: [{ id: 1, title: 'One', status: 'draft' }] });
    vi.mocked(client.post).mockResolvedValue({ data: { id: 1, status: 'published' } });
    mountAdmin();
    fireEvent.click(await screen.findByText(en.adminInkStory.publish));
    await waitFor(() => expect(client.post).toHaveBeenCalledWith('/admin/ink-stories/1/publish/'));
  });
});
