import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen, waitFor } from '@testing-library/react';
import { MemoryRouter, Routes, Route } from 'react-router-dom';
import client from '@/api/client';
import { simulationService } from '../services/simulationService';
import SimulationDetail from './SimulationDetail';

vi.mock('react-i18next', () => ({
  initReactI18next: { type: '3rdParty', init: () => {} },
  useTranslation: () => ({ t: (k: string) => k, i18n: { language: 'en' } }),
}));
vi.mock('@/api/client', () => ({ default: { get: vi.fn(), post: vi.fn() } }));
vi.mock('../services/simulationService', () => ({
  simulationService: { getTemplate: vi.fn(), getMyHistory: vi.fn() },
}));
vi.mock('../services/dynamicSimulationService', () => ({ dynamicSimulationService: {} }));

const renderAt = (slug: string) =>
  render(
    <MemoryRouter initialEntries={[`/simulations/${slug}`]}>
      <Routes>
        <Route path="/simulations/:slug" element={<SimulationDetail />} />
        <Route path="/simulations/:slug/play" element={<div>PLAY PAGE</div>} />
      </Routes>
    </MemoryRouter>,
  );

beforeEach(() => {
  vi.mocked(client.get).mockReset();
  vi.mocked(simulationService.getTemplate).mockReset();
  vi.mocked(simulationService.getMyHistory).mockResolvedValue([]);
});

describe('SimulationDetail with a v2 scenario', () => {
  it('redirects to the v2 play page when the legacy template is 404 and the briefing answers', async () => {
    vi.mocked(simulationService.getTemplate).mockRejectedValue({ response: { status: 404 }, message: 'x' });
    vi.mocked(client.get).mockResolvedValue({ data: {} });
    renderAt('marketing-budget-v2');
    expect(await screen.findByText('PLAY PAGE')).toBeTruthy();
  });

  it('shows the error when neither legacy nor v2 knows the slug', async () => {
    vi.mocked(simulationService.getTemplate).mockRejectedValue({ response: { status: 404 }, message: 'Request failed with status code 404' });
    vi.mocked(client.get).mockRejectedValue({ response: { status: 404 } });
    renderAt('nope');
    await waitFor(() => expect(screen.queryByText('PLAY PAGE')).toBeNull());
    expect(await screen.findByText('simulationDetail.notAvailable')).toBeTruthy();
    expect(screen.queryByText(/Request failed with status code 404/)).toBeNull();
  });

  it('shows the translated load-failed text, not the raw message, for other errors', async () => {
    vi.mocked(simulationService.getTemplate).mockRejectedValue({ response: { status: 500 }, message: 'Request failed with status code 500' });
    vi.mocked(client.get).mockRejectedValue({ response: { status: 404 } });
    renderAt('broken');
    expect(await screen.findByText('simulationDetail.loadFailed')).toBeTruthy();
    expect(screen.queryByText(/Request failed/)).toBeNull();
  });
});
