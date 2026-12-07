import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen } from '@testing-library/react';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import en from '@/i18n/en.json';
import ar from '@/i18n/ar.json';
import ProgramSessions from './ProgramSessions';
import { programsApi } from '@/api';

let lang = 'en';

function translate(key: string, opts?: Record<string, unknown>) {
  const dict = lang === 'ar' ? ar : en;
  const v = key.split('.').reduce<unknown>((o, k) => (o as Record<string, unknown>)?.[k], dict);
  if (typeof v !== 'string') return key;
  return v.replace('{{count}}', String(opts?.count ?? ''));
}

vi.mock('react-i18next', () => ({
  initReactI18next: { type: '3rdParty', init: () => {} },
  useTranslation: () => ({ t: translate, i18n: { language: lang } }),
}));
vi.mock('@/api', async (orig) => {
  const actual = await orig<typeof import('@/api')>();
  return { ...actual, programsApi: { sessions: vi.fn() } };
});

const sessions = programsApi.sessions as unknown as ReturnType<typeof vi.fn>;

function show() {
  const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return render(
    <QueryClientProvider client={qc}>
      <ProgramSessions slug="p1" />
    </QueryClientProvider>,
  );
}

beforeEach(() => {
  lang = 'en';
  sessions.mockReset();
});

describe('ProgramSessions', () => {
  it('shows enrolled links and materials (EN)', async () => {
    sessions.mockResolvedValue({
      data: {
        results: [{
          order: 1, title: 'Kickoff', description: 'Welcome', starts_at: null, duration_minutes: 45,
          links_visible: true, join_url: 'https://meet.example.com/x',
          prework: [{ title: 'Read this', url: 'https://example.com/a' }],
          materials: [{ title: 'Slides', url: 'https://example.com/s' }],
        }],
      },
    });
    show();
    expect(await screen.findByText('Kickoff')).toBeTruthy();
    expect(screen.getByText(en.programs.sessions)).toBeTruthy();
    expect(screen.getByRole('link', { name: en.programs.sessionJoin })).toHaveAttribute('href', 'https://meet.example.com/x');
    expect(screen.getByRole('link', { name: 'Slides' })).toHaveAttribute('rel', 'noopener noreferrer');
    expect(screen.getByText(en.programs.sessionPrework)).toBeTruthy();
    expect(screen.queryByTestId('program-sessions-locked')).toBeNull();
  });

  it('shows the enrol note and no links when not enrolled (AR)', async () => {
    lang = 'ar';
    sessions.mockResolvedValue({
      data: { results: [{ order: 1, title: 'الانطلاق', description: '', starts_at: null, duration_minutes: 30, links_visible: false }] },
    });
    show();
    expect(await screen.findByText('الانطلاق')).toBeTruthy();
    expect(screen.getByTestId('program-sessions-locked').textContent).toBe(ar.programs.sessionEnrolToSee);
    expect(screen.queryByRole('link')).toBeNull();
  });

  it('renders nothing when there are no sessions', async () => {
    sessions.mockResolvedValue({ data: { results: [] } });
    show();
    await vi.waitFor(() => expect(sessions).toHaveBeenCalled());
    expect(screen.queryByTestId('program-sessions')).toBeNull();
  });

  it('renders nothing on a 404 (flag off)', async () => {
    sessions.mockRejectedValue({ response: { status: 404 } });
    show();
    await vi.waitFor(() => expect(sessions).toHaveBeenCalled());
    expect(screen.queryByTestId('program-sessions')).toBeNull();
  });
});
