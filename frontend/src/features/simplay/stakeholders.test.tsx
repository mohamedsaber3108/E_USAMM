import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import en from '@/i18n/en.json';
import ar from '@/i18n/ar.json';
import client from '@/api/client';
import StakeholdersPanel from './StakeholdersPanel';
import StakeholderRun from './StakeholderRun';
import StakeholderDebrief from './StakeholderDebrief';
import StakeholderScenarioList from './StakeholderScenarioList';
import type { PanelState, RunView, ReportCard, StakeholderDebriefData } from './stakeholdersApi';

let lang = 'en';
vi.mock('react-i18next', () => ({
  initReactI18next: { type: '3rdParty', init: () => {} },
  useTranslation: () => ({
    t: (key: string, o?: Record<string, unknown>) => {
      const v = key.split('.').reduce<unknown>((x, k) => (x as Record<string, unknown>)?.[k], lang === 'ar' ? ar : en);
      if (typeof v !== 'string') return key;
      return v.replace(/\{\{(\w+)\}\}/g, (_m, n) => String(o?.[n] ?? ''));
    },
    i18n: { language: lang },
  }),
}));
vi.mock('@/api/client', () => ({ default: { get: vi.fn(), post: vi.fn() } }));

const flat = (o: unknown, p = ''): string[] =>
  Object.entries(o as Record<string, unknown>).flatMap(([k, v]) =>
    typeof v === 'object' && v !== null ? flat(v, `${p}${k}.`) : [`${p}${k}`]);

const state = (left = 9): PanelState => ({
  tick: 9 - left, turns_total: 9, turns_left: left,
  stakeholders: [
    { id: 'leila', name: 'Leila', role: 'Engineering lead', trust: 38, mood: 'wary' },
    { id: 'karim', name: 'Karim', role: 'Sales director', trust: 25, mood: 'cold' },
  ],
});
const card = (kind: 'practice' | 'scored', round: number): ReportCard => ({
  round, kind, counts: kind === 'scored', score: 61.5, won: true, turns: 9, turns_total: 9, pressure_turns: 0,
  stakeholders: [{ id: 'leila', name: 'Leila', start: 30, end: 60 }],
  best_move: { tick: 2, stakeholder: 'leila', approach: 'inform', delta: 8 }, worst_move: null,
});
const view = (over: Partial<RunView> = {}): RunView => ({
  session_id: 4, scenario: 'feature_cut_alignment', title: 'Cut the feature list', intro: 'You lead a team.',
  status: 'in_progress', plan: { practice: 1, scored: 2 },
  rounds: [{ number: 1, kind: 'practice', status: 'open', score: null, report_card: null }],
  current: { number: 1, kind: 'practice', state: state(), log: [] }, ...over,
});

beforeEach(() => {
  lang = 'en';
  vi.mocked(client.get).mockReset();
  vi.mocked(client.post).mockReset();
});

describe('translations', () => {
  it('EN and AR have the same simStakeholders keys', () => {
    expect(flat(ar.simStakeholders).sort()).toEqual(flat(en.simStakeholders).sort());
  });
});

describe('StakeholdersPanel', () => {
  it('shows a meter per person with the public trust value and sends the chosen approach and message', () => {
    const onTurn = vi.fn();
    render(<StakeholdersPanel state={state()} log={[]} busy={false} onTurn={onTurn} />);
    const meters = screen.getAllByRole('meter');
    expect(meters).toHaveLength(2);
    expect(meters[0].getAttribute('aria-valuenow')).toBe('38');
    expect(meters[0].getAttribute('aria-label')).toBe('Trust of Leila');
    expect(screen.getByText(/Wary/)).toBeTruthy();
    fireEvent.click(screen.getByLabelText(/Negotiate/));
    fireEvent.change(screen.getByLabelText(/What you say/), { target: { value: ' a fair offer ' } });
    fireEvent.click(screen.getByText('Talk to Karim'));
    expect(onTurn).toHaveBeenCalledWith('karim', 'negotiate', 'a fair offer');
  });

  it('turns are blocked while busy or when no turns are left', () => {
    const { rerender } = render(<StakeholdersPanel state={state()} log={[]} busy onTurn={vi.fn()} />);
    expect((screen.getByText('Talk to Leila') as HTMLButtonElement).disabled).toBe(true);
    rerender(<StakeholdersPanel state={state(0)} log={[]} busy={false} onTurn={vi.fn()} />);
    expect((screen.getByText('Talk to Leila') as HTMLButtonElement).disabled).toBe(true);
  });

  it('meter animation only runs when motion is allowed', () => {
    render(<StakeholdersPanel state={state()} log={[]} busy={false} onTurn={vi.fn()} />);
    const bar = screen.getAllByRole('meter')[0].firstElementChild as HTMLElement;
    expect(bar.className).toContain('motion-safe:transition');
    expect(bar.className).not.toMatch(/(^|\s)transition/);
  });

  it('renders in Arabic and logs replies newest first', () => {
    lang = 'ar';
    const log = [
      { id: 'a', tick: 1, stakeholder: 'leila', approach: 'listen' as const, reaction: 'warmer' as const, text: 'ليلى: حسنًا', source: 'template' },
      { id: 'b', tick: 2, stakeholder: 'karim', approach: 'pressure' as const, reaction: 'cooler' as const, text: 'كريم: لا', source: 'template' },
    ];
    render(<StakeholdersPanel state={state()} log={log} busy={false} onTurn={vi.fn()} />);
    const items = screen.getByTestId('sh-log').querySelectorAll('li');
    expect(items[0].textContent).toContain('كريم: لا');
    expect(screen.getByText(ar.simStakeholders.panel.title)).toBeTruthy();
  });
});

describe('StakeholderRun', () => {
  it('plays a practice turn, closes the round, reads the report card, then continues', async () => {
    const afterTurn = view({
      current: {
        number: 1, kind: 'practice', state: state(8),
        log: [{ id: 't1', tick: 1, stakeholder: 'leila', approach: 'listen', reaction: 'warmer', text: 'Leila relaxes.', source: 'template' }],
      },
    });
    const afterClose = view({
      rounds: [
        { number: 1, kind: 'practice', status: 'closed', score: 61.5, report_card: card('practice', 1) },
        { number: 2, kind: 'scored', status: 'open', score: null, report_card: null },
      ],
      current: { number: 2, kind: 'scored', state: state(), log: [] },
    });
    vi.mocked(client.post)
      .mockResolvedValueOnce({ data: view() })
      .mockResolvedValueOnce({ data: afterTurn })
      .mockResolvedValueOnce({ data: afterClose });
    render(<StakeholderRun scenario="feature_cut_alignment" />);
    fireEvent.click(screen.getByText(en.simStakeholders.start));
    expect(await screen.findByText('Cut the feature list')).toBeTruthy();
    fireEvent.click(screen.getByText('Talk to Leila'));
    expect(await screen.findByText('Leila relaxes.')).toBeTruthy();
    const body = vi.mocked(client.post).mock.calls[1][1] as Record<string, string>;
    expect(body).toMatchObject({ stakeholder: 'leila', approach: 'listen' });
    expect(body.turn_id).toMatch(/^[A-Za-z0-9_-]{1,64}$/);
    fireEvent.click(screen.getByText(en.simStakeholders.endPractice));
    expect(await screen.findByTestId('sh-report-card')).toBeTruthy();
    expect(screen.getByText(en.simStakeholders.card.practiceNote)).toBeTruthy();
    fireEvent.click(screen.getByText(en.simStakeholders.card.next));
    await waitFor(() => expect(screen.getByText(en.simStakeholders.finishRound)).toBeTruthy());
    // a scored round cannot be finished before its turns are used
    expect((screen.getByText(en.simStakeholders.finishRound) as HTMLButtonElement).disabled).toBe(true);
  });

  it('a failed turn is retried with the same turn id', async () => {
    vi.mocked(client.post)
      .mockResolvedValueOnce({ data: view() })
      .mockRejectedValueOnce(new Error('net'))
      .mockResolvedValueOnce({ data: view() });
    render(<StakeholderRun scenario="feature_cut_alignment" />);
    fireEvent.click(screen.getByText(en.simStakeholders.start));
    fireEvent.click(await screen.findByText('Talk to Leila'));
    expect(await screen.findByText(en.simStakeholders.turnError)).toBeTruthy();
    fireEvent.click(screen.getByText('Talk to Leila'));
    await waitFor(() => expect(vi.mocked(client.post)).toHaveBeenCalledTimes(3));
    const calls = vi.mocked(client.post).mock.calls;
    expect((calls[1][1] as { turn_id: string }).turn_id).toBe((calls[2][1] as { turn_id: string }).turn_id);
  });

  it('shows an error when the run cannot start', async () => {
    vi.mocked(client.post).mockRejectedValueOnce(new Error('404'));
    render(<StakeholderRun scenario="feature_cut_alignment" />);
    fireEvent.click(screen.getByText(en.simStakeholders.start));
    expect((await screen.findByRole('alert')).textContent).toBe(en.simStakeholders.startError);
  });
});

describe('StakeholderDebrief', () => {
  const data: StakeholderDebriefData = {
    session_id: 4, scenario: 'Cut the feature list', focus_round: 3,
    what_happened: [{ round: 3, kind: 'scored', score: 61.5, report_card: card('scored', 3),
      turns: [{ tick: 1, stakeholder: 'Leila', approach: 'inform', reaction: 'warmer', trust_before: 30, trust_after: 38 }] }],
    why: [{ code: 'goal_met', ticks: [], text: 'You won enough trust to reach the goal (round 3).' }],
    experts: { score: 64, your_score: 61.5, moves: [{ stakeholder: 'Leila', approach: 'inform', text: 'With Leila, experts lead with informing.' }] },
    next_time: ['Next time, speak to Mona early.'], can_rerun: true,
  };

  it('shows the four parts and offers a second run', async () => {
    vi.mocked(client.get).mockResolvedValue({ data });
    const again = vi.fn();
    render(<StakeholderDebrief sessionId={4} onAgain={again} />);
    expect(await screen.findByText('You won enough trust to reach the goal (round 3).')).toBeTruthy();
    expect(screen.getByText('With Leila, experts lead with informing.')).toBeTruthy();
    expect(screen.getByText('Next time, speak to Mona early.')).toBeTruthy();
    expect(screen.getByText(/30 → 38/)).toBeTruthy();
    fireEvent.click(screen.getByText(en.simStakeholders.debrief.again));
    expect(again).toHaveBeenCalled();
    expect(vi.mocked(client.get).mock.calls[0][1]).toEqual({ params: { lang: 'en' } });
  });

  it('shows an error when the debrief fails', async () => {
    vi.mocked(client.get).mockRejectedValue(new Error('409'));
    render(<StakeholderDebrief sessionId={4} />);
    expect((await screen.findByRole('alert')).textContent).toBe(en.simStakeholders.debrief.error);
  });
});

describe('StakeholderScenarioList', () => {
  it('links each scenario to its play page', async () => {
    vi.mocked(client.get).mockResolvedValue({ data: { scenarios: [{ id: 'feature_cut_alignment', title: 'Cut the feature list', turns: 9, rounds: 3 }] } });
    render(<MemoryRouter><StakeholderScenarioList /></MemoryRouter>);
    const link = await screen.findByRole('link', { name: /Start/ });
    expect(link.getAttribute('href')).toBe('/simulations/stakeholders/feature_cut_alignment');
  });

  it('renders nothing when the switch is off (404)', async () => {
    vi.mocked(client.get).mockRejectedValue(new Error('404'));
    const { container } = render(<MemoryRouter><StakeholderScenarioList /></MemoryRouter>);
    await waitFor(() => expect(client.get).toHaveBeenCalled());
    expect(container.innerHTML).toBe('');
  });
});
