import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import en from '@/i18n/en.json';
import ar from '@/i18n/ar.json';
import DiscussionPanel from './DiscussionPanel';
import AdminDiscussions from '@/pages/AdminDiscussions';

vi.mock('react-i18next', () => ({
  initReactI18next: { type: '3rdParty', init: () => {} },
  useTranslation: () => ({
    t: (key: string, opts?: Record<string, unknown>) => {
      const v = key.split('.').reduce<unknown>((o, k) => (o as Record<string, unknown>)?.[k], en);
      return typeof v === 'string' ? v.replace('{{count}}', String(opts?.count ?? '')) : key;
    },
    i18n: { language: 'en' },
  }),
}));
vi.mock('@/contexts/AuthContext', () => ({
  useAuth: () => ({ user: { is_staff: true, is_superuser: false }, isLoading: false }),
}));
vi.mock('@/components/SEO', () => ({ default: () => null }));

const api = vi.hoisted(() => ({
  threads: vi.fn(),
  thread: vi.fn(),
  createThread: vi.fn(),
  reply: vi.fn(),
  accept: vi.fn(),
  react: vi.fn(),
  reportPost: vi.fn(),
  reportThread: vi.fn(),
  moderation: { list: vi.fn(), hide: vi.fn(), dismiss: vi.fn() },
}));
vi.mock('@/api/discussions', () => ({ discussionsApi: api }));

const wrap = (ui: React.ReactElement) => {
  const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return render(
    <QueryClientProvider client={qc}>
      <MemoryRouter>{ui}</MemoryRouter>
    </QueryClientProvider>,
  );
};

const thread = {
  id: 7, lesson_id: 1, type: 'question', title: 'How do loops work?', body: '', author_name: 'Alice',
  is_mine: false, status: 'open', pinned: false, post_count: 0, created_at: '2026-01-01T00:00:00Z',
};

beforeEach(() => vi.clearAllMocks());

describe('DiscussionPanel', () => {
  it('renders nothing while the server flag is off (404)', async () => {
    api.threads.mockRejectedValue({ response: { status: 404 } });
    wrap(<DiscussionPanel lessonId={1} />);
    await waitFor(() => expect(api.threads).toHaveBeenCalled());
    expect(screen.queryByTestId('discussion-panel')).toBeNull();
  });

  it('lists threads when the flag is on', async () => {
    api.threads.mockResolvedValue({ data: { results: [thread], can_share_solution: false } });
    wrap(<DiscussionPanel lessonId={1} />);
    expect(await screen.findByText('How do loops work?')).toBeTruthy();
    expect(screen.getByText(en.discussions.panelTitle)).toBeTruthy();
  });

  it('shows "Share your solution" only after the learner submitted their own', async () => {
    api.thread.mockResolvedValue({ data: { thread, posts: [] } });
    api.threads.mockResolvedValue({ data: { results: [thread], can_share_solution: false } });
    const first = wrap(<DiscussionPanel lessonId={1} />);
    fireEvent.click(await screen.findByText('How do loops work?'));
    await screen.findByLabelText(en.discussions.reply);
    expect(screen.queryByText(en.discussions.shareSolution)).toBeNull();
    first.unmount();

    api.threads.mockResolvedValue({ data: { results: [thread], can_share_solution: true } });
    wrap(<DiscussionPanel lessonId={1} />);
    fireEvent.click(await screen.findByText('How do loops work?'));
    expect(await screen.findByText(en.discussions.shareSolution)).toBeTruthy();
  });
});

describe('AdminDiscussions', () => {
  it('lists open reports and hides one', async () => {
    const row = {
      id: 3, target: 'post', thread_id: 7, lesson_id: 1, excerpt: 'rude words', target_author_name: 'Alice',
      target_hidden: false, reporter_name: 'Bob', reason: 'abuse', note: '', status: 'open', created_at: '2026-01-01T00:00:00Z',
    };
    api.moderation.list.mockResolvedValue({ data: { results: [row] } });
    api.moderation.hide.mockResolvedValue({ data: {} });
    wrap(<AdminDiscussions />);
    expect(await screen.findByText('rude words')).toBeTruthy();
    fireEvent.click(screen.getByRole('button', { name: en.discussions.mod.hide }));
    await waitFor(() => expect(api.moderation.hide).toHaveBeenCalledWith(3));
  });
});

describe('discussions strings', () => {
  it('has the same keys in English and Arabic', () => {
    const keys = (o: Record<string, unknown>, p = ''): string[] =>
      Object.entries(o).flatMap(([k, v]) =>
        v && typeof v === 'object' ? keys(v as Record<string, unknown>, `${p}${k}.`) : [`${p}${k}`],
      );
    expect(keys(ar.discussions).sort()).toEqual(keys(en.discussions).sort());
  });
});
