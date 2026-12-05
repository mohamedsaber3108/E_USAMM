import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen, fireEvent } from '@testing-library/react';
import { useState } from 'react';
import en from '@/i18n/en.json';
import ar from '@/i18n/ar.json';
import OrderStepsCard from './OrderStepsCard';
import { startOrder } from './cardItems';
import { getCardRenderer } from './registry';
import type { CardRendererProps } from './types';

const lang = vi.hoisted(() => ({ current: 'en' }));

vi.mock('react-i18next', () => ({
  useTranslation: () => ({
    t: (key: string, vars?: Record<string, unknown>) => {
      const dict = lang.current === 'ar' ? ar : en;
      const v = key.split('.').reduce<unknown>((o, k) => (o as Record<string, unknown>)?.[k], dict);
      if (typeof v !== 'string') return key;
      return v.replace(/\{\{(\w+)\}\}/g, (_, k: string) => String(vars?.[k] ?? ''));
    },
    i18n: { language: lang.current },
  }),
}));

beforeEach(() => { lang.current = 'en'; document.dir = 'ltr'; });

const items = [{ id: 'a', text: 'Mix' }, { id: 'b', text: 'Bake' }, { id: 'c', text: 'Serve' }];
const detail = {
  id: 5, card_id: 'o1', title: 'Order', title_ar: '', type: 'quiz' as const, variant: 'order_steps', phase: null,
  content: 'Put the steps in order.', content_ar: '',
  details: { items },
  details_ar: { items: [{ id: 'a', text: 'اخلط' }, { id: 'b', text: 'اخبز' }, { id: 'c', text: 'قدّم' }] },
};
const base = { card_id: 1, score: 0, feedback: null, attempts: 1, lesson: null, next_card_id: null };

function Harness({ result = null, disabled = false, onSeen }: { result?: CardRendererProps['result']; disabled?: boolean; onSeen?: (v: unknown) => void }) {
  const [answer, setAnswer] = useState<unknown>(null);
  return (
    <OrderStepsCard
      slug="x" title="Order" cardType="quiz" detail={detail}
      choice={null} onChoice={() => {}} text="" onText={() => {}}
      answer={answer} onAnswer={v => { setAnswer(v); onSeen?.(v); }}
      disabled={disabled} result={result}
    />
  );
}

const names = () => screen.getAllByRole('listitem').map(li => items.find(i => li.textContent?.includes(i.text))?.id);

describe('OrderStepsCard', () => {
  it('renders every step and is picked by the registry', () => {
    expect(getCardRenderer('quiz', 'order_steps')).toBe(OrderStepsCard);
    render(<Harness />);
    expect(screen.getAllByRole('listitem')).toHaveLength(3);
    expect(startOrder([], 1)).toEqual([]);
    expect(startOrder(items, 5)).not.toEqual(['a', 'b', 'c']);
  });

  it('offers the shown order as the answer without any move', () => {
    const seen = vi.fn();
    render(<Harness onSeen={seen} />);
    expect(seen).toHaveBeenCalledTimes(1);
    expect(seen.mock.calls[0][0]).toEqual(names());
  });

  it('reorders with the keyboard-operable move buttons and sends the id list', () => {
    const seen = vi.fn();
    render(<Harness onSeen={seen} />);
    const before = names();
    const first = items.find(i => i.id === before[0])!;
    const btn = screen.getByRole('button', { name: `Move ${first.text} down` });
    btn.focus();
    fireEvent.click(btn); // Enter or Space on a focused button is a click
    const after = names();
    expect(after).toEqual([before[1], before[0], before[2]]);
    expect(seen.mock.calls.at(-1)?.[0]).toEqual(after);
    expect(screen.getByTestId('card-status').textContent).toBe(`${first.text} is now number 2 of 3`);
  });

  it('has a keyboard sensor drag handle for every step', () => {
    render(<Harness />);
    const handles = screen.getAllByRole('button', { name: /^Drag / });
    expect(handles).toHaveLength(3);
    expect(handles[0].getAttribute('aria-roledescription')).toBe('sortable');
    expect(handles[0].getAttribute('tabindex')).toBe('0');
  });

  it('disables the first up and the last down button', () => {
    render(<Harness />);
    const o = names().map(id => items.find(i => i.id === id)!);
    expect((screen.getByRole('button', { name: `Move ${o[0].text} up` }) as HTMLButtonElement).disabled).toBe(true);
    expect((screen.getByRole('button', { name: `Move ${o[2].text} down` }) as HTMLButtonElement).disabled).toBe(true);
  });

  it('shows per-item feedback and the explanation from the grade response', () => {
    const result = {
      ...base, is_correct: false, explanation: 'Mix first.',
      // The server sends objects here for these variants; the shared type still says string[].
      per_option_feedback: [{ id: 'a', in_place: true }, { id: 'b', in_place: false }, { id: 'c', in_place: false }] as unknown as string[],
    };
    render(<Harness result={result} disabled />);
    expect(screen.getAllByText(en.learn.dnd.inPlace)).toHaveLength(1);
    expect(screen.getAllByText(en.learn.dnd.notInPlace)).toHaveLength(2);
    expect(screen.getByTestId('card-status').textContent).toContain(en.learn.mcq.incorrect);
    expect(screen.getByTestId('card-status').textContent).toContain('Mix first.');
    expect((screen.getAllByRole('button', { name: /^Move / })[0] as HTMLButtonElement).disabled).toBe(true);
  });

  it('shows the Arabic items and explanation in Arabic RTL with logical classes', () => {
    lang.current = 'ar';
    document.dir = 'rtl';
    const result = { ...base, is_correct: true, explanation: 'EN', explanation_ar: 'لأن' };
    render(<Harness result={result} disabled />);
    expect(screen.getByText('اخلط')).toBeTruthy();
    expect(screen.getByTestId('card-status').textContent).toContain('لأن');
    expect(document.body.innerHTML).toContain('text-start');
    expect(document.body.innerHTML).not.toMatch(/\b(text-(left|right)|[mp][lr]-)/);
  });

  it('has the same learn.dnd keys in Arabic', () => {
    expect(Object.keys(ar.learn.dnd).sort()).toEqual(Object.keys(en.learn.dnd).sort());
  });

  it('renders no list when the items are missing', () => {
    render(<OrderStepsCard slug="x" title="t" cardType="quiz" detail={{ ...detail, details: {}, details_ar: {} }} choice={null} onChoice={() => {}} text="" onText={() => {}} disabled={false} result={null} />);
    expect(screen.queryByRole('list')).toBeNull();
  });
});
