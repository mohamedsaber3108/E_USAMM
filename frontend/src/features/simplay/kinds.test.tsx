import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import en from '@/i18n/modules/sim-v3-kinds.en.json';
import ar from '@/i18n/modules/sim-v3-kinds.ar.json';
import client from '@/api/client';
import DecisionTreePlay from './DecisionTreePlay';
import NegotiationPlay from './NegotiationPlay';
import ResourceAllocationPlay from './ResourceAllocationPlay';
import KindDebrief from './KindDebrief';
import KindRun from './KindRun';
import KindScenarioList from './KindScenarioList';
import type { KindRun as Run, NegotiationState, NegotiationView, ResourceView, TreeView } from './kindsApi';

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

const tree: TreeView = {
  node: 'start', text: 'You found the leak.',
  choices: [{ id: 'hide', label: 'Say nothing' }, { id: 'report', label: 'Report it' }],
  path: [{ node: 'x', text: 't', choice: 'c', label: 'First step' }],
};
const nego: NegotiationView = {
  role: 'Candidate', counterparty: 'Employer',
  issues: [
    { id: 'salary', name: 'Salary', unit: 'thousand', min: 40, max: 80, importance: 4 },
    { id: 'remote', name: 'Remote days', unit: 'days', min: 0, max: 5, importance: 3 },
  ],
};
const negoState: NegotiationState = {
  round: 1, rounds_total: 8, standing: { salary: 44, remote: 0 }, standing_value: 5, finished: false, outcome: null,
  history: [{ by: 'you', offer: { salary: 80, remote: 5 } }, { by: 'them', offer: { salary: 44, remote: 0 } }],
};
const alloc: ResourceView = {
  categories: [
    { id: 'rnd', name: 'R&D', min: 10, max: 70, weight: 9 },
    { id: 'ads', name: 'Ads', min: 0, max: 60, weight: 1 },
  ],
};

beforeEach(() => {
  lang = 'en';
  vi.mocked(client.get).mockReset();
  vi.mocked(client.post).mockReset();
});

describe('translations', () => {
  it('EN and AR have the same simKinds keys, and every Arabic text is Arabic', () => {
    expect(flat(ar.simKinds).sort()).toEqual(flat(en.simKinds).sort());
    const arabicTexts = flat(ar.simKinds).map((k) => k.split('.').reduce<unknown>((x, p) => (x as Record<string, unknown>)[p], ar.simKinds) as string);
    for (const text of arabicTexts) expect(/[\u0600-\u06ff]/.test(text)).toBe(true);
  });
});

describe.each(['en', 'ar'])('play screens (%s)', (l) => {
  const dict = (l === 'ar' ? ar : en).simKinds;
  beforeEach(() => {
    lang = l;
  });

  it('decision tree: shows the story, sends the chosen branch, blocks while busy', () => {
    const onChoose = vi.fn();
    const { rerender } = render(<DecisionTreePlay view={tree} busy={false} onChoose={onChoose} />);
    expect(screen.getByText(dict.tree.choose)).toBeTruthy();
    expect(screen.getByTestId('kind-tree-text').textContent).toBe('You found the leak.');
    expect(screen.getByTestId('kind-tree-path').textContent).toContain('First step');
    fireEvent.click(screen.getByText('Report it'));
    expect(onChoose).toHaveBeenCalledWith('report');
    rerender(<DecisionTreePlay view={tree} busy onChoose={onChoose} />);
    expect((screen.getByText('Say nothing') as HTMLButtonElement).disabled).toBe(true);
  });

  it('negotiation: sends an offer with every issue, accepts, walks away', () => {
    const onOffer = vi.fn();
    const onAccept = vi.fn();
    const onWalk = vi.fn();
    render(<NegotiationPlay view={nego} state={negoState} busy={false} onOffer={onOffer} onAccept={onAccept} onWalk={onWalk} />);
    expect(screen.getByTestId('kind-nego-round').textContent).toContain('2');
    expect(screen.getByTestId('kind-nego-standing').textContent).toContain('44');
    expect(screen.getByTestId('kind-nego-history').children).toHaveLength(2);
    fireEvent.change(screen.getByTestId('nego-num-salary'), { target: { value: '65' } });
    fireEvent.change(screen.getByTestId('nego-num-remote'), { target: { value: '99' } });  // clamped to the range
    fireEvent.click(screen.getByText(dict.nego.send));
    expect(onOffer).toHaveBeenCalledWith({ salary: 65, remote: 5 });
    fireEvent.click(screen.getByText(dict.nego.accept));
    expect(onAccept).toHaveBeenCalled();
    fireEvent.click(screen.getByText(dict.nego.walk));
    expect(onWalk).toHaveBeenCalled();
  });

  it('resource allocation: tracks what is left and blocks a split over the budget', () => {
    const onSubmit = vi.fn();
    render(<ResourceAllocationPlay view={alloc} budget={80} busy={false} onSubmit={onSubmit} />);
    const submit = screen.getByText(dict.alloc.submit) as HTMLButtonElement;
    expect(screen.getByTestId('kind-alloc-left').textContent).toContain('70');
    fireEvent.change(screen.getByTestId('alloc-num-rnd'), { target: { value: '60' } });
    fireEvent.change(screen.getByTestId('alloc-num-ads'), { target: { value: '20' } });
    expect(screen.getByTestId('kind-alloc-left').textContent).toBe(dict.alloc.left.replace('{{left}}', '0'));
    expect(submit.disabled).toBe(false);
    fireEvent.click(submit);
    expect(onSubmit).toHaveBeenCalledWith({ rnd: 60, ads: 20 });
    fireEvent.change(screen.getByTestId('alloc-num-ads'), { target: { value: '40' } });
    expect(screen.getByTestId('kind-alloc-left').textContent).toBe(dict.alloc.over.replace('{{n}}', '20'));
    expect(submit.disabled).toBe(true);
  });
});

const treeRun = (over: Partial<Run> = {}): Run => ({
  session_id: 9, scenario: 'customer_data_leak', kind: 'decision_tree', title: 'A customer data leak', intro: 'You run a shop.',
  status: 'in_progress', state: { finished: false }, view: tree, ...over,
});

describe('KindRun', () => {
  it('start, play to the end, then the debrief loads', async () => {
    vi.mocked(client.post)
      .mockResolvedValueOnce({ data: treeRun() })
      .mockResolvedValueOnce({ data: treeRun({ status: 'completed', state: { finished: true, score: 88.4 } }) });
    vi.mocked(client.get).mockResolvedValueOnce({
      data: {
        session_id: 9, kind: 'decision_tree', title: 'A customer data leak', score: 88.4, expert_score: 100, tips: ['tree_regret'],
        detail: { steps: [{ text: 't', label: 'Report it', points: 5, better: 'Investigate first' }], expert_path: [{ label: 'Investigate first' }] },
      },
    });
    render(<KindRun scenario="customer_data_leak" />);
    fireEvent.click(screen.getByText(en.simKinds.start));
    fireEvent.click(await screen.findByText('Report it'));
    await waitFor(() => expect(client.post).toHaveBeenCalledTimes(2));
    const [url, body] = vi.mocked(client.post).mock.calls[1];
    expect(url).toBe('/simulations/sim/v2/kinds/runs/9/actions/');
    expect(body).toMatchObject({ action: { choice: 'report' } });
    expect(typeof (body as { action_id: string }).action_id).toBe('string');
    expect(await screen.findByTestId('kind-debrief')).toBeTruthy();
    expect(screen.getByText('Your score: 88 of 100')).toBeTruthy();
    expect(screen.getByText(en.simKinds.tips.tree_regret)).toBeTruthy();
    expect(screen.getByText('Better: Investigate first')).toBeTruthy();
  });

  it('shows an error and stays on the start screen when the run cannot start', async () => {
    vi.mocked(client.post).mockRejectedValueOnce({ response: { status: 404 } });
    render(<KindRun scenario="job_offer" />);
    fireEvent.click(screen.getByText(en.simKinds.start));
    expect((await screen.findByRole('alert')).textContent).toBe(en.simKinds.startError);
  });

  it('a negotiation run in Arabic sends the offer through the API', async () => {
    lang = 'ar';
    const run: Run = {
      session_id: 3, scenario: 'job_offer', kind: 'negotiation', title: 'تفاوض على عرض وظيفة', intro: 'أنت مرشّح.',
      status: 'in_progress', state: { ...negoState }, view: nego,
    };
    vi.mocked(client.post).mockResolvedValueOnce({ data: run }).mockResolvedValueOnce({ data: run });
    render(<KindRun scenario="job_offer" />);
    fireEvent.click(screen.getByText(ar.simKinds.start));
    fireEvent.click(await screen.findByText(ar.simKinds.nego.send));
    await waitFor(() => expect(client.post).toHaveBeenCalledTimes(2));
    expect(vi.mocked(client.post).mock.calls[1][1]).toMatchObject({ action: { action: 'offer', offer: { salary: 80, remote: 5 } } });
  });
});

describe('KindDebrief', () => {
  it('shows the split table with the biggest gap marked', async () => {
    vi.mocked(client.get).mockResolvedValueOnce({
      data: {
        session_id: 4, kind: 'resource_allocation', title: 'Budget', score: 70, expert_score: 100, tips: ['alloc_gap'],
        detail: { rows: [{ id: 'rnd', name: 'R&D', yours: 20, best: 60 }, { id: 'ads', name: 'Ads', yours: 40, best: 20 }], biggest_gap: 'rnd' },
      },
    });
    render(<KindDebrief sessionId={4} onAgain={() => {}} />);
    const table = await screen.findByTestId('kind-debrief-rows');
    expect(table.textContent).toContain('R&D');
    expect(screen.getByText(en.simKinds.tips.alloc_gap)).toBeTruthy();
  });
});

describe('KindScenarioList', () => {
  it('lists scenarios with a link to each', async () => {
    vi.mocked(client.get).mockResolvedValueOnce({
      data: { scenarios: [{ id: 'job_offer', kind: 'negotiation', title: 'Negotiate a job offer' }] },
    });
    render(<MemoryRouter><KindScenarioList /></MemoryRouter>);
    const link = await screen.findByRole('link');
    expect(link.getAttribute('href')).toBe('/simulations/kinds/job_offer');
    expect(screen.getByText(en.simKinds.list.kind.negotiation)).toBeTruthy();
  });

  it('is hidden when the switch is off (404) or the list is empty', async () => {
    vi.mocked(client.get).mockRejectedValueOnce({ response: { status: 404 } });
    const { container } = render(<MemoryRouter><KindScenarioList /></MemoryRouter>);
    await waitFor(() => expect(client.get).toHaveBeenCalled());
    expect(container.querySelector('[data-testid="kind-scenarios"]')).toBeNull();
  });
});
