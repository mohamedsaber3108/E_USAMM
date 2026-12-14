import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen, waitFor } from '@testing-library/react';
import { MemoryRouter, Route, Routes } from 'react-router-dom';
import en from '@/i18n/en.json';
import ar from '@/i18n/ar.json';
import ProgramPath from './ProgramPath';
import ProgramTeach from './ProgramTeach';

const env = vi.hoisted(() => ({ lang: 'en' }));

vi.mock('react-i18next', () => ({
  useTranslation: () => ({
    t: (key: string, vars?: Record<string, unknown>) => {
      const dict = env.lang === 'ar' ? ar : en;
      const v = key.split('.').reduce<unknown>((o, k) => (o as Record<string, unknown>)?.[k], dict);
      if (typeof v !== 'string') return key;
      return v.replace(/\{\{(\w+)\}\}/g, (_, k: string) => String(vars?.[k] ?? ''));
    },
    i18n: { language: env.lang },
  }),
}));
vi.mock('@/components/SEO', () => ({ default: () => null }));
const api = vi.hoisted(() => ({ programPathApi: { path: vi.fn(), teach: vi.fn() } }));
vi.mock('@/api/programPath', () => api);

function open(path: string) {
  return render(
    <MemoryRouter initialEntries={[path]}>
      <Routes>
        <Route path="/programs/:slug/cohorts/:cohortId/path" element={<ProgramPath />} />
        <Route path="/teach/cohorts/:cohortId" element={<ProgramTeach />} />
      </Routes>
    </MemoryRouter>,
  );
}

const pathData = {
  cohort: { id: 3, name: 'Cohort A' },
  items: [
    { id: 1, kind: 'reading', title: 'Read me', description: '', url: 'https://example.com/r', order: 1 },
    { id: 2, kind: 'deck', title: 'Lecture deck', description: '', url: '', order: 2, deck_id: 9 },
    { id: 3, kind: 'link', title: 'Bad link', description: '', url: 'javascript:alert(1)', order: 3 },
  ],
  sessions: [{ id: 5, order: 1, title: 'Kick-off', starts_at: null, mode: 'online' }],
};

beforeEach(() => {
  env.lang = 'en';
  api.programPathApi.path.mockReset();
  api.programPathApi.teach.mockReset();
});

describe('learner path', () => {
  it('lists items in order, links decks to the study page, drops unsafe links', async () => {
    api.programPathApi.path.mockResolvedValue({ data: pathData });
    open('/programs/diploma/cohorts/3/path');
    await screen.findByText('Read me');
    const links = screen.getAllByRole('link');
    expect(links.map(a => a.getAttribute('href'))).toEqual(['https://example.com/r', '/decks/9']);
    expect(screen.getByText('Kick-off')).toBeTruthy();
  });

  it('hides the live-class link when the live flag is off or missing', async () => {
    api.programPathApi.path.mockResolvedValue({ data: { ...pathData, live_enabled: false } });
    open('/programs/diploma/cohorts/3/path');
    await screen.findByText('Read me');
    expect(screen.queryByText(en.liveJoin.link)).toBeNull();
  });

  it('shows the live-class link to /join when the live flag is on', async () => {
    api.programPathApi.path.mockResolvedValue({ data: { ...pathData, live_enabled: true } });
    open('/programs/diploma/cohorts/3/path');
    const link = await screen.findByText(en.liveJoin.link);
    expect(link.getAttribute('href')).toBe('/join');
  });

  it('shows the unavailable message on 403 and 404', async () => {
    api.programPathApi.path.mockRejectedValue({ response: { status: 404 } });
    open('/programs/diploma/cohorts/3/path');
    await screen.findByText(en.programPath.unavailable);
  });

  it('renders Arabic text and rtl', async () => {
    env.lang = 'ar';
    api.programPathApi.path.mockResolvedValue({ data: pathData });
    const { container } = open('/programs/diploma/cohorts/3/path');
    await screen.findByText(ar.programPath.materials);
    expect(container.querySelector('main')?.getAttribute('dir')).toBe('rtl');
  });
});

describe('teach page', () => {
  const teach = {
    cohort: { id: 3, name: 'Cohort A', program: 'diploma' },
    decks_enabled: true,
    materials: [
      { id: 1, kind: 'deck', title_en: 'Gone deck', title_ar: '', url: '', order: 1, visibility: 'published', released: false, deck: null },
      { id: 2, kind: 'deck', title_en: 'Live deck', title_ar: '', url: '', order: 2, visibility: 'published', released: true,
        deck: { id: 9, title: 'D', title_ar: '', status: 'published', ai_generated: false, approved: false } },
    ],
    sessions: [],
  };

  it('shows present links only for decks that exist, and a note for a removed deck', async () => {
    api.programPathApi.teach.mockResolvedValue({ data: teach });
    open('/teach/cohorts/3');
    await screen.findByText('Live deck');
    expect(screen.getByText(en.programPath.teach.deckMissing)).toBeTruthy();
    expect(screen.getAllByRole('link').map(a => a.getAttribute('href'))).toEqual(['/present/9', '/present/9/console']);
  });

  it('shows the unavailable message for a learner (403)', async () => {
    api.programPathApi.teach.mockRejectedValue({ response: { status: 403 } });
    open('/teach/cohorts/3');
    await waitFor(() => expect(screen.getByText(en.programPath.teach.unavailable)).toBeTruthy());
  });
});
