import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen, waitFor } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import en from '@/i18n/en.json';
import ar from '@/i18n/ar.json';
import client from '@/api/client';
import Simulations from './Simulations';

let lang = 'en';
vi.mock('react-i18next', () => ({
  initReactI18next: { type: '3rdParty', init: () => {} },
  useTranslation: () => ({
    t: (key: string, fallback?: string) => {
      const v = key.split('.').reduce<unknown>((o, k) => (o as Record<string, unknown>)?.[k], lang === 'ar' ? ar : en);
      return typeof v === 'string' ? v : typeof fallback === 'string' ? fallback : key;
    },
    i18n: { language: lang },
  }),
}));
vi.mock('@/api/client', () => ({ default: { get: vi.fn(), post: vi.fn() } }));
vi.mock('../services/simulationService', () => ({
  simulationService: { getTemplates: vi.fn().mockResolvedValue([]), getMyHistory: vi.fn().mockResolvedValue([]) },
}));
vi.mock('../services/dynamicSimulationService', () => ({ dynamicSimulationService: {} }));
vi.mock('@/components/ui/use-toast', () => ({ useToast: () => ({ toast: vi.fn() }) }));

const scenarios = { scenarios: [{ id: 'marketing_budget_v2', title: 'Marketing budget', ticks: 30 }] };

const renderPage = () => render(<MemoryRouter><Simulations /></MemoryRouter>);

// One client module serves the page and the v2 list: answer by URL.
const answer = (v2: () => Promise<unknown>) =>
  vi.mocked(client.get).mockImplementation(((url: string) =>
    url === '/simulations/sim/v2/scenarios/' ? v2() : Promise.resolve({ data: [] })) as never);

beforeEach(() => {
  lang = 'en';
  vi.mocked(client.get).mockReset();
});

describe('Simulations page', () => {
  it('lists v2 scenarios with a Play link to /simulations/:slug/play', async () => {
    answer(() => Promise.resolve({ data: scenarios }));
    renderPage();
    const play = await screen.findByRole('link', { name: /Play/ });
    expect(play.getAttribute('href')).toBe('/simulations/marketing-budget-v2/play');
    expect(screen.getByRole('heading', { name: 'Marketing budget' })).toBeTruthy();
    expect(client.get).toHaveBeenCalledWith('/simulations/sim/v2/scenarios/');
  });

  it('hides the whole section when the API answers 404', async () => {
    answer(() => Promise.reject({ response: { status: 404 } }));
    renderPage();
    await waitFor(() => expect(client.get).toHaveBeenCalled());
    expect(screen.queryByTestId('v2-scenarios')).toBeNull();
    expect(screen.queryByText(en.simPlayV2.list.title)).toBeNull();
  });

  it('links to the history page', async () => {
    answer(() => Promise.reject({ response: { status: 404 } }));
    renderPage();
    const link = await screen.findByRole('link', { name: en.sim.viewHistory });
    expect(link.getAttribute('href')).toBe('/simulations/history');
  });

  it('shows Arabic strings for the section and the history link', async () => {
    lang = 'ar';
    answer(() => Promise.resolve({ data: scenarios }));
    renderPage();
    expect(await screen.findByText(ar.simPlayV2.list.title)).toBeTruthy();
    expect(screen.getByRole('link', { name: new RegExp(ar.simPlayV2.list.play) })).toBeTruthy();
    expect(screen.getByRole('link', { name: ar.sim.viewHistory })).toBeTruthy();
  });
});

describe('locale keys', () => {
  it('en and ar have the same simPlayV2 keys', () => {
    const keys = (o: unknown, p = ''): string[] =>
      typeof o === 'object' && o !== null
        ? Object.entries(o).flatMap(([k, v]) => keys(v, `${p}.${k}`)) : [p];
    expect(keys(ar.simPlayV2).sort()).toEqual(keys(en.simPlayV2).sort());
  });
});
