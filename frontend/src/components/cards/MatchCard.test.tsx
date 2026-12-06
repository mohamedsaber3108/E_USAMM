import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen, fireEvent } from '@testing-library/react';
import { useState } from 'react';
import en from '@/i18n/en.json';
import ar from '@/i18n/ar.json';
import MatchCard from './MatchCard';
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

const detail = {
  id: 6, card_id: 'm1', title: 'Match', title_ar: '', type: 'quiz' as const, variant: 'match', phase: null,
  content: 'Match the pairs.', content_ar: '',
  details: {
    left: [{ id: 'l1', text: 'Cat' }, { id: 'l2', text: 'Dog' }],
    right: [{ id: 'r1', text: 'Meow' }, { id: 'r2', text: 'Woof' }],
  },
  details_ar: {
    left: [{ id: 'l1', text: 'قطة' }, { id: 'l2', text: 'كلب' }],
    right: [{ id: 'r1', text: 'مواء' }, { id: 'r2', text: 'نباح' }],
  },
};
const base = { card_id: 1, score: 0, feedback: null, attempts: 1, lesson: null, next_card_id: null };

function Harness({ result = null, disabled = false, onSeen }: { result?: CardRendererProps['result']; disabled?: boolean; onSeen?: (v: unknown) => void }) {
  const [answer, setAnswer] = useState<unknown>(null);
  return (
    <MatchCard
      slug="x" title="Match" cardType="quiz" detail={detail}
      choice={null} onChoice={() => {}} text="" onText={() => {}}
      answer={answer} onAnswer={v => { setAnswer(v); onSeen?.(v); }}
      disabled={disabled} result={result}
    />
  );
}

describe('MatchCard', () => {
  it('renders every row and choice and is picked by the registry', () => {
    expect(getCardRenderer('quiz', 'match')).toBe(MatchCard);
    render(<Harness />);
    expect(screen.getAllByRole('listitem')).toHaveLength(2);
    expect(screen.getAllByRole('combobox')).toHaveLength(2);
    expect(screen.getByText('Meow', { selector: 'div' })).toBeTruthy();
    expect(screen.getByText('Woof', { selector: 'div' })).toBeTruthy();
  });

  it('matches with the keyboard-operable select and sends an id map', () => {
    const seen = vi.fn();
    render(<Harness onSeen={seen} />);
    fireEvent.change(screen.getByRole('combobox', { name: 'Match for Cat' }), { target: { value: 'r1' } });
    expect(seen).toHaveBeenLastCalledWith({ l1: 'r1' });
    fireEvent.change(screen.getByRole('combobox', { name: 'Match for Dog' }), { target: { value: 'r2' } });
    expect(seen).toHaveBeenLastCalledWith({ l1: 'r1', l2: 'r2' });
  });

  it('moves a choice that is given to a second row, so each choice is used once', () => {
    const seen = vi.fn();
    render(<Harness onSeen={seen} />);
    fireEvent.change(screen.getByRole('combobox', { name: 'Match for Cat' }), { target: { value: 'r1' } });
    fireEvent.change(screen.getByRole('combobox', { name: 'Match for Dog' }), { target: { value: 'r1' } });
    expect(seen).toHaveBeenLastCalledWith({ l2: 'r1' });
  });

  it('clears a match and sends null when none is left', () => {
    const seen = vi.fn();
    render(<Harness onSeen={seen} />);
    fireEvent.change(screen.getByRole('combobox', { name: 'Match for Cat' }), { target: { value: 'r1' } });
    fireEvent.click(screen.getByRole('button', { name: 'Remove the match for Cat' }));
    expect(seen).toHaveBeenLastCalledWith(null);
  });

  it('makes choices draggable with keyboard focus (dnd-kit keyboard sensor)', () => {
    render(<Harness />);
    const chip = screen.getByText('Meow', { selector: 'div' });
    expect(chip.getAttribute('tabindex')).toBe('0');
    expect(chip.getAttribute('aria-roledescription')).toBe('draggable');
  });

  it('shows per-item feedback and the explanation from the grade response', () => {
    const result = {
      ...base, is_correct: false, explanation: 'Cats meow.',
      // The server sends objects here for these variants; the shared type still says string[].
      per_option_feedback: [{ left_id: 'l1', correct: true }, { left_id: 'l2', correct: false }] as unknown as string[],
    };
    render(<Harness result={result} disabled />);
    expect(screen.getAllByText(en.learn.dnd.matchRight)).toHaveLength(1);
    expect(screen.getAllByText(en.learn.dnd.matchWrong)).toHaveLength(1);
    expect(screen.getByTestId('card-status').textContent).toContain('Cats meow.');
    expect((screen.getAllByRole('combobox')[0] as HTMLSelectElement).disabled).toBe(true);
  });

  it('shows Arabic text in RTL with logical classes', () => {
    lang.current = 'ar';
    document.dir = 'rtl';
    render(<Harness result={{ ...base, is_correct: true, explanation: 'EN', explanation_ar: 'لأن' }} disabled />);
    expect(screen.getByText('قطة')).toBeTruthy();
    expect(screen.getByTestId('card-status').textContent).toContain('لأن');
    expect(document.body.innerHTML).toContain('text-start');
    expect(document.body.innerHTML).not.toMatch(/\b(text-(left|right)|[mp][lr]-)/);
  });

  it('ignores a bad answer shape', () => {
    render(
      <MatchCard slug="x" title="t" cardType="quiz" detail={detail} choice={null} onChoice={() => {}} text="" onText={() => {}}
        answer={{ l1: 'nope', zz: 'r1' }} onAnswer={() => {}} disabled={false} result={null} />,
    );
    expect((screen.getByRole('combobox', { name: 'Match for Cat' }) as HTMLSelectElement).value).toBe('');
  });
});
