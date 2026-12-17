import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen, fireEvent } from '@testing-library/react';
import en from '@/i18n/en.json';
import ar from '@/i18n/ar.json';
import { expectNoAxeViolations } from '@/test/axe';
import { withSimA11y, pickDescription } from './SimA11y';
import ConsequenceReveal from './ConsequenceReveal';
import PrioritizationInterface from './PrioritizationInterface';
import DashboardInterface from './DashboardInterface';
import CareerMapPanel from './CareerMapPanel';

const env = vi.hoisted(() => ({ lang: 'en' }));
vi.mock('react-i18next', () => ({
  useTranslation: () => ({
    t: (key: string, second?: unknown) => {
      const dict = env.lang === 'ar' ? ar : en;
      const v = key.split('.').reduce<unknown>((o, k) => (o as Record<string, unknown>)?.[k], dict);
      if (typeof v === 'string') return v;
      return typeof second === 'string' ? second : key;
    },
    i18n: { language: env.lang },
  }),
}));
vi.mock('../../api/client', () => ({ default: { post: vi.fn() } }));

function setMotionQuery(reduce: boolean) {
  window.matchMedia = ((q: string) => ({
    matches: reduce && q.includes('reduce'),
    media: q,
    addEventListener: () => {},
    removeEventListener: () => {},
  })) as unknown as typeof window.matchMedia;
}

const Stub = (_p: { a11y?: { description?: string; description_ar?: string } }) => (
  <div>
    <button>One</button>
    <button>Two</button>
    <button>Three</button>
    <input aria-label="Notes" />
  </div>
);
const Wrapped = withSimA11y(Stub);
const FixedWrapped = withSimA11y(Stub, { toggle: false, closable: false });
// dnd-kit marks the dragged handle with aria-roledescription and aria-pressed="true".
const DragWrapped = withSimA11y(() => (
  <div>
    <button aria-roledescription="draggable" aria-pressed="true">Drag me</button>
  </div>
));
const KeyOwners = withSimA11y(() => (
  <div>
    <button data-testid="handle" aria-roledescription="draggable">H</button>
    <div role="tablist"><button data-testid="tab" role="tab">T</button></div>
    <div role="radiogroup"><button data-testid="radio" role="radio" aria-checked="true">R</button></div>
    <button>Plain</button>
  </div>
));

const task = (a11y?: unknown) => ({
  id: 1,
  title: 'Rank them',
  description: 'Order the items',
  input_type: 'prioritization' as const,
  options: [
    { id: 'a', title: 'Alpha', description: 'First' },
    { id: 'b', title: 'Beta', description: 'Second' },
  ],
  constraints: {},
  context: a11y ? { a11y } : {},
});

// jsdom has no ResizeObserver; recharts' ResponsiveContainer needs one.
globalThis.ResizeObserver ??= class { observe() {} unobserve() {} disconnect() {} } as unknown as typeof ResizeObserver;

beforeEach(() => {
  env.lang = 'en';
  setMotionQuery(false);
});

describe.each(['en', 'ar'] as const)('simulation a11y wrapper (%s)', lang => {
  beforeEach(() => {
    env.lang = lang;
  });

  it('announces the spec description in a polite region', () => {
    render(<Wrapped a11y={{ description: 'English text', description_ar: 'نص عربي' }} />);
    const region = screen.getByTestId('a11y-description');
    expect(region.getAttribute('aria-live')).toBe('polite');
    expect(region.textContent).toBe(lang === 'ar' ? 'نص عربي' : 'English text');
    expect(region.getAttribute('dir')).toBe(lang === 'ar' ? 'rtl' : 'ltr');
  });

  it('shows the neutral generic label when the spec has no description', () => {
    render(<Wrapped />);
    expect(screen.getByTestId('a11y-description').textContent).toBe((lang === 'ar' ? ar : en).p27A11y.simGenericLabel);
  });

  it('keyboard only: arrows step, Esc returns focus to the opener', () => {
    const outside = document.createElement('button');
    document.body.appendChild(outside);
    outside.focus();
    render(<Wrapped />);
    const one = screen.getByText('One');
    const group = one.closest('[data-sim-a11y]') as HTMLElement;
    fireEvent.focus(one, { relatedTarget: outside });
    one.focus();
    const fwd = lang === 'ar' ? 'ArrowLeft' : 'ArrowRight';
    const back = lang === 'ar' ? 'ArrowRight' : 'ArrowLeft';
    fireEvent.keyDown(one, { key: fwd });
    expect(document.activeElement).toBe(screen.getByText('Two'));
    fireEvent.keyDown(screen.getByText('Two'), { key: back });
    expect(document.activeElement).toBe(one);
    fireEvent.keyDown(one, { key: 'Escape' });
    expect(document.activeElement).toBe(outside);
    expect(group.getAttribute('role')).toBe('group');
    outside.remove();
  });

  it('leaves arrow keys alone inside a text field', () => {
    render(<Wrapped />);
    const input = screen.getByLabelText('Notes');
    input.focus();
    const ev = fireEvent.keyDown(input, { key: 'ArrowRight' });
    expect(ev).toBe(true);
    expect(document.activeElement).toBe(input);
  });

  it('Esc does not leave while a drag is in progress', () => {
    const outside = document.createElement('button');
    document.body.appendChild(outside);
    render(<DragWrapped />);
    const handle = screen.getByText('Drag me');
    fireEvent.focus(handle, { relatedTarget: outside });
    handle.focus();
    fireEvent.keyDown(handle, { key: 'Escape' });
    expect(document.activeElement).toBe(handle);
    outside.remove();
  });

  it('Esc does nothing on a panel that cannot be closed, and with no opener', () => {
    const outside = document.createElement('button');
    document.body.appendChild(outside);
    const { unmount } = render(<FixedWrapped />);
    const one = screen.getByText('One');
    fireEvent.focus(one, { relatedTarget: outside });
    one.focus();
    fireEvent.keyDown(one, { key: 'Escape' });
    expect(document.activeElement).toBe(one);
    unmount();
    render(<Wrapped />);
    const two = screen.getByText('Two');
    two.focus();
    fireEvent.keyDown(two, { key: 'Escape' });
    expect(document.activeElement).toBe(two);
    outside.remove();
  });

  it('leaves arrows, Home and End to drag handles and to buttons inside widgets that own them', () => {
    render(<KeyOwners />);
    for (const id of ['handle', 'tab', 'radio']) {
      const el = screen.getByTestId(id);
      el.focus();
      for (const key of ['ArrowRight', 'ArrowLeft', 'Home', 'End']) {
        expect(fireEvent.keyDown(el, { key })).toBe(true);
        expect(document.activeElement).toBe(el);
      }
    }
  });

  it('reduced motion: follows the system setting and the switch', () => {
    setMotionQuery(true);
    const { container } = render(<Wrapped />);
    const group = container.querySelector('[data-sim-a11y]') as HTMLElement;
    expect(group.getAttribute('data-reduced-motion')).toBe('true');
    const sw = screen.getByRole('button', { name: (lang === 'ar' ? ar : en).p27A11y.reduceMotion });
    expect(sw.getAttribute('aria-pressed')).toBe('true');
    fireEvent.click(sw);
    expect(group.getAttribute('data-reduced-motion')).toBe('false');
  });

  it('wrapped stub is axe clean', async () => {
    const { container } = render(<Wrapped a11y={{ description: 'x', description_ar: 'س' }} />);
    await expectNoAxeViolations(container);
  });

  it('ConsequenceReveal: description from spec, axe clean, reduced motion on', async () => {
    setMotionQuery(true);
    const { container } = render(
      <ConsequenceReveal
        evaluation={{ score: 12, consequence_narrative: 'It went well', impact_summary: 'Good', resource_changes: { time: 2 }, feedback_points: ['One'], ...({ a11y: { description: 'Result card', description_ar: 'بطاقة النتيجة' } } as object) } as never}
        onContinue={() => {}}
      />,
    );
    expect(container.querySelector('[data-reduced-motion="true"]')).not.toBeNull();
    await expectNoAxeViolations(container);
  });

  it('PrioritizationInterface is axe clean', async () => {
    const { container } = render(
      <PrioritizationInterface {...({ sessionId: 1, tasks: [task({ description: 'Ranking list', description_ar: 'قائمة الترتيب' })], onSubmitTask: () => {} } as never)} />,
    );
    await expectNoAxeViolations(container);
  });

  it('DashboardInterface is axe clean', async () => {
    const props = {
      sessionId: 1,
      kpis: { rev: 10 },
      kpiDefinitions: [{ id: 'rev', name: 'Revenue', value: 10, unit: '%', good: 8, previous: 9 }],
      tasks: [{ ...task(), input_type: 'dashboard', options: undefined }],
      companyName: 'Acme',
      week: 1,
      day: 1,
      score: 5,
      onSubmitTask: () => {},
    };
    const { container } = render(<DashboardInterface {...(props as never)} />);
    await expectNoAxeViolations(container);
  });

  it('CareerMapPanel is axe clean', async () => {
    const props = {
      currentWeek: 2,
      totalWeeks: 8,
      score: 40,
      seniority: 'junior',
      milestones: [{ week: 1, title: 'Start', achieved: true, icon: 'star' }],
      projects: [{ id: 'p', name: 'Launch', status: 'active', progress: 30, priority: 'high' }],
      stakeholders: [{ id: 's', name: 'Sam', role: 'Lead', trust_level: 50, mood: 'happy' }],
      onClose: () => {},
    };
    const { container } = render(<CareerMapPanel {...(props as never)} />);
    await expectNoAxeViolations(container);
  });

  it('PrioritizationInterface: reads a11y from tasks[0].context and keeps working', () => {
    render(
      <PrioritizationInterface
        {...({ sessionId: 1, tasks: [task({ description: 'Ranking list', description_ar: 'قائمة الترتيب' })], onSubmitTask: () => {} } as never)}
      />,
    );
    expect(screen.getByTestId('a11y-description').textContent).toBe(lang === 'ar' ? 'قائمة الترتيب' : 'Ranking list');
    expect(screen.getByText('Alpha')).toBeTruthy();
  });
});

describe('pickDescription', () => {
  it('ignores non-string values and falls back across languages', () => {
    expect(pickDescription({ a11y: { description: 5 } }, 'en')).toBe('');
    expect(pickDescription({ a11y: { description: 'E' } }, 'ar')).toBe('E');
    expect(pickDescription({ scene: { a11y: { description_ar: 'ع' } } }, 'en')).toBe('ع');
    expect(pickDescription({}, 'en')).toBe('');
  });
});
