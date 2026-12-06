import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen, fireEvent } from '@testing-library/react';
import { MemoryRouter, Route, Routes, matchRoutes } from 'react-router-dom';
import { createActor } from 'xstate';
import en from '@/i18n/en.json';
import ar from '@/i18n/ar.json';
import client from '@/api/client';
import { simPlayMachine, isV2PlayRoute } from '@/features/simplay/machine';
import SimulationPlayV2 from './SimulationPlayV2';
import SimulationDetail from './SimulationDetail';

vi.mock('@/services/simulationService', () => ({
  simulationService: {
    getTemplate: vi.fn().mockResolvedValue({
      id: 1, slug: 'marketing-budget-v2', title: 'Marketing budget', description: 'd', difficulty: 'beginner',
      estimated_minutes: 10, xp_reward: 5, learning_objectives: [], target_skills: [], experience_type: 'x',
      simulation_mode: 'guided', passing_score: 5, max_score: 10, time_mode: 'relaxed',
    }),
    getMyHistory: vi.fn().mockResolvedValue([]),
  },
}));
vi.mock('@/services/dynamicSimulationService', () => ({ dynamicSimulationService: {} }));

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

vi.mock('@/api/client', () => ({ default: { get: vi.fn() } }));

const briefing = {
  language: 'en',
  fallback: false,
  is_tutorial: false,
  briefing: { role: 'Marketing lead', context: 'Budget is tight', objectives: ['Grow sales'] },
};

function renderAt(path: string) {
  return render(
    <MemoryRouter initialEntries={[path]}>
      <Routes>
        <Route path="/simulations/:slug/play" element={<SimulationPlayV2 />} />
        <Route path="/simulations/:slug" element={<div>detail page</div>} />
      </Routes>
    </MemoryRouter>,
  );
}

beforeEach(() => {
  lang = 'en';
  vi.mocked(client.get).mockReset();
});

describe('stage machine', () => {
  it('walks briefing, planning, operate, debrief in order', () => {
    const a = createActor(simPlayMachine).start();
    const seen = [a.getSnapshot().value];
    for (let i = 0; i < 3; i++) {
      a.send({ type: 'NEXT' });
      seen.push(a.getSnapshot().value);
    }
    expect(seen).toEqual(['briefing', 'planning', 'operate', 'debrief']);
  });

  it('cannot jump to debrief from briefing or planning', () => {
    const a = createActor(simPlayMachine).start();
    a.send({ type: 'NEXT' });
    expect(a.getSnapshot().value).toBe('planning');
    expect(a.getSnapshot().can({ type: 'NEXT' })).toBe(true);
    a.send({ type: 'FINISH' } as never);
    a.send({ type: 'GOTO_DEBRIEF' } as never);
    expect(a.getSnapshot().value).toBe('planning');
  });

  it('stays in debrief at the end', () => {
    const a = createActor(simPlayMachine).start();
    a.send({ type: 'NEXT' });
    a.send({ type: 'NEXT' });
    a.send({ type: 'NEXT' });
    a.send({ type: 'NEXT' });
    expect(a.getSnapshot().value).toBe('debrief');
  });
});

describe('SimulationPlayV2', () => {
  it('shows the briefing, then a plain coming-next message', async () => {
    vi.mocked(client.get).mockResolvedValue({ data: briefing });
    renderAt('/simulations/marketing-budget-v2/play');
    expect(await screen.findByText('Marketing lead')).toBeTruthy();
    expect(screen.getByText('Grow sales')).toBeTruthy();
    const call = vi.mocked(client.get).mock.calls[0];
    expect(call[0]).toBe('/simulations/sim/v2/scenarios/marketing_budget_v2/briefing/');
    fireEvent.click(screen.getByText(en.simPlayV2.start));
    expect(screen.getByText(en.simPlayV2.comingNext)).toBeTruthy();
    expect(screen.getByText(en.simPlayV2.stage.planning)).toBeTruthy();
  });

  it('redirects to the detail page on 404 (flag off)', async () => {
    vi.mocked(client.get).mockRejectedValue({ response: { status: 404 } });
    renderAt('/simulations/marketing-budget-v2/play');
    expect(await screen.findByText('detail page')).toBeTruthy();
  });

  it('shows an error, not a redirect, on a server error', async () => {
    vi.mocked(client.get).mockRejectedValue({ response: { status: 500 } });
    renderAt('/simulations/marketing-budget-v2/play');
    expect(await screen.findByText(en.simPlayV2.loadError)).toBeTruthy();
  });

  it('asks for Arabic and renders Arabic text', async () => {
    lang = 'ar';
    vi.mocked(client.get).mockResolvedValue({ data: { ...briefing, language: 'ar' } });
    renderAt('/simulations/marketing-budget-v2/play');
    expect(await screen.findByText(ar.simPlayV2.briefingTitle)).toBeTruthy();
    expect(vi.mocked(client.get).mock.calls[0][1]).toEqual({ params: { lang: 'ar' } });
  });

  it('has the same keys in Arabic and English', () => {
    expect(Object.keys(ar.simPlayV2)).toEqual(Object.keys(en.simPlayV2));
    expect(Object.keys(ar.simPlayV2.stage)).toEqual(Object.keys(en.simPlayV2.stage));
  });
});

describe('detail page link', () => {
  function renderDetail() {
    return render(
      <MemoryRouter initialEntries={['/simulations/marketing-budget-v2']}>
        <Routes>
          <Route path="/simulations/:slug" element={<SimulationDetail />} />
        </Routes>
      </MemoryRouter>,
    );
  }

  it('shows the new-version link when the briefing answers 200', async () => {
    vi.mocked(client.get).mockResolvedValue({ data: briefing });
    renderDetail();
    const link = await screen.findByText(en.simDetail.tryNewVersion);
    expect(link.closest('a')?.getAttribute('href')).toBe('/simulations/marketing-budget-v2/play');
    expect(vi.mocked(client.get).mock.calls[0][0]).toBe(
      '/simulations/sim/v2/scenarios/marketing_budget_v2/briefing/');
  });

  it('hides the link when the briefing answers 404 (flag off or nothing published)', async () => {
    vi.mocked(client.get).mockRejectedValue({ response: { status: 404 } });
    renderDetail();
    expect(await screen.findByText(en.simDetail.startSimulation)).toBeTruthy();
    expect(screen.queryByText(en.simDetail.tryNewVersion)).toBeNull();
  });

  it('has the Arabic string', () => {
    expect(ar.simDetail.tryNewVersion).toBeTruthy();
  });
});

describe('routes', () => {
  const routes = [
    { path: '/simulations/:slug/play', id: 'v2' },
    { path: '/simulations/:slug', id: 'detail' },
    { path: '/simulations/play/:slug', id: 'legacy' },
    { path: '/simulations/dynamic/:sessionId', id: 'dynamic' },
    { path: '/simulations/history', id: 'history' },
  ];
  const idOf = (p: string) => matchRoutes(routes, p)?.[0].route.id;

  it('legacy routes still resolve to their own pages', () => {
    expect(idOf('/simulations/play/abc')).toBe('legacy');
    expect(idOf('/simulations/dynamic/5')).toBe('dynamic');
    expect(idOf('/simulations/history')).toBe('history');
    expect(idOf('/simulations/abc')).toBe('detail');
    expect(idOf('/simulations/abc/play')).toBe('v2');
  });

  it('full-screen rule matches only the v2 player path', () => {
    expect(isV2PlayRoute('/simulations/abc/play')).toBe(true);
    expect(isV2PlayRoute('/simulations/abc')).toBe(false);
    expect(isV2PlayRoute('/simulations/play/abc')).toBe(false);
  });
});
