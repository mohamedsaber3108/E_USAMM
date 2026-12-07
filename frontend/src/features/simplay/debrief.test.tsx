import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import en from '@/i18n/en.json';
import ar from '@/i18n/ar.json';
import client from '@/api/client';
import DebriefStage from './DebriefStage';
import type { Debrief } from './debriefApi';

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

const base: Debrief = {
  session_id: 9, scenario: 'marketing_budget_v2', ticks_played: 30,
  timeline: [
    { kind: 'decision', id: 'a1', tick: 0, action: 'set_spend', value: 1500 },
    { kind: 'consult', id: 'c1', tick: 4, advisor: 'cfo', cost: { ticks: 1 }, source: 'template', text: 'Watch the cash.' },
  ],
  events: [{ tick: 20, id: 'competitor_launch', message: 'A competitor launches a big campaign.' }],
  kpis: { start: { cash: 10000 }, end: { cash: 12500.456 } },
  evidence: [{ competency: 'adaptability', rule: 'reacts_to_shock', tick: 22, positive: true, weight: 1, detail: 'lowered spend' }],
  competencies: { adaptability: 0.75, risk_awareness: 0.5 },
  radar: { available: false }, expert: { available: false },
  attempts: [
    { session_id: 9, completed_at: null, current: true, competencies: { adaptability: 0.75 } },
    { session_id: 3, completed_at: null, current: false, competencies: { adaptability: 0.4 } },
  ],
  reflection: null,
};

beforeEach(() => {
  lang = 'en';
  vi.mocked(client.get).mockReset();
  vi.mocked(client.post).mockReset();
  vi.mocked(client.get).mockResolvedValue({ data: base });
});

describe('DebriefStage', () => {
  it('shows timeline, events, evidence with ticks, numbers and previous run', async () => {
    render(<DebriefStage sessionId={9} />);
    expect(await screen.findByText(en.simPlayV2.debrief.title)).toBeTruthy();
    expect(client.get).toHaveBeenCalledWith('/simulations/sim/v2/sessions/9/debrief/');
    expect(screen.getByText('Watch the cash.')).toBeTruthy();
    expect(screen.getByText(/A competitor launches a big campaign\./)).toBeTruthy();
    expect(screen.getByText(/lowered spend/)).toBeTruthy();
    expect(screen.getByText('12500.46')).toBeTruthy();
    expect(screen.getByText('75%')).toBeTruthy();
    expect(screen.getByText('40%')).toBeTruthy();
  });

  it('shows plain messages for missing parts and no radar below 4 competencies', async () => {
    vi.mocked(client.get).mockResolvedValue({ data: { ...base, evidence: [], timeline: [], events: [], attempts: [] } });
    render(<DebriefStage sessionId={9} />);
    expect(await screen.findByText(en.simPlayV2.debrief.evidenceEmpty)).toBeTruthy();
    expect(screen.getByText(en.simPlayV2.debrief.timelineEmpty)).toBeTruthy();
    expect(screen.getByText(en.simPlayV2.debrief.attemptsNone)).toBeTruthy();
    expect(screen.getByText(en.simPlayV2.debrief.expertNone)).toBeTruthy();
    expect(screen.queryByTestId('radar')).toBeNull();
  });

  it('draws the radar only when the server allows it', async () => {
    vi.mocked(client.get).mockResolvedValue({ data: { ...base, radar: { available: true } } });
    render(<DebriefStage sessionId={9} />);
    expect(await screen.findByTestId('radar')).toBeTruthy();
  });

  it('saves the reflection and shows it saved', async () => {
    vi.mocked(client.post).mockResolvedValue({ data: { reflection: { text: 'Wait less.', saved_at: 'x' } } });
    render(<DebriefStage sessionId={9} />);
    const box = (await screen.findByLabelText(en.simPlayV2.debrief.reflectionHelp)) as HTMLTextAreaElement;
    fireEvent.change(box, { target: { value: 'Wait less.' } });
    fireEvent.click(screen.getByText(en.simPlayV2.debrief.save));
    await waitFor(() => expect(client.post).toHaveBeenCalledWith(
      '/simulations/sim/v2/sessions/9/reflection/', { text: 'Wait less.' }));
    expect(await screen.findByText(en.simPlayV2.debrief.saved)).toBeTruthy();
  });

  it('shows an error when saving fails and when loading fails', async () => {
    vi.mocked(client.post).mockRejectedValue(new Error('net'));
    const { unmount } = render(<DebriefStage sessionId={9} />);
    const box = await screen.findByLabelText(en.simPlayV2.debrief.reflectionHelp);
    fireEvent.change(box, { target: { value: 'x' } });
    fireEvent.click(screen.getByText(en.simPlayV2.debrief.save));
    expect(await screen.findByText(en.simPlayV2.debrief.saveError)).toBeTruthy();
    unmount();
    vi.mocked(client.get).mockRejectedValue(new Error('net'));
    render(<DebriefStage sessionId={9} />);
    expect(await screen.findByText(en.simPlayV2.debrief.loadError)).toBeTruthy();
  });

  it('renders in Arabic with numbers kept left to right', async () => {
    lang = 'ar';
    const { container } = render(<div dir="rtl"><DebriefStage sessionId={9} /></div>);
    expect(await screen.findByText(ar.simPlayV2.debrief.title)).toBeTruthy();
    expect(container.querySelectorAll('bdi[dir="ltr"]').length).toBeGreaterThan(0);
  });
});
