import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen, fireEvent } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { useState } from 'react';
import en from '@/i18n/en.json';
import ar from '@/i18n/ar.json';
import McqCard from './McqCard';
import type { CardRendererProps } from './types';

const lang = vi.hoisted(() => ({ current: 'en' }));

vi.mock('react-i18next', () => ({
  useTranslation: () => ({
    t: (key: string) => {
      const dict = lang.current === 'ar' ? ar : en;
      const v = key.split('.').reduce<unknown>((o, k) => (o as Record<string, unknown>)?.[k], dict);
      return typeof v === 'string' ? v : key;
    },
    i18n: { language: lang.current },
  }),
}));

beforeEach(() => { lang.current = 'en'; document.dir = 'ltr'; });

const detail = {
  id: 1, card_id: 'q1', title: 'Pick', title_ar: '', type: 'quiz' as const, variant: 'mcq', phase: null,
  content: 'What is let?', content_ar: '',
  details: { options: ['A keyword', 'A fruit', 'A color'], explanation: 'from details, must not show' },
  details_ar: { options: ['كلمة', 'فاكهة', 'لون'] },
};

function Harness({ result = null, disabled = false }: { result?: CardRendererProps['result']; disabled?: boolean }) {
  const [choice, setChoice] = useState<number | null>(null);
  return (
    <MemoryRouter>
      <McqCard
        slug="js" title="Pick" cardType="quiz" detail={detail}
        choice={choice} onChoice={setChoice} text="" onText={() => {}}
        disabled={disabled} result={result}
      />
    </MemoryRouter>
  );
}

const base = { card_id: 1, score: 0, feedback: null, attempts: 1, lesson: null, next_card_id: null };

describe('McqCard', () => {
  it('renders options as radios and selects with click', () => {
    render(<Harness />);
    expect(screen.getAllByRole('radio')).toHaveLength(3);
    fireEvent.click(screen.getByRole('radio', { name: 'A fruit' }));
    expect(screen.getByRole('radio', { name: 'A fruit' }).getAttribute('aria-checked')).toBe('true');
  });

  it('moves the selection with arrow keys', () => {
    render(<Harness />);
    const first = screen.getByRole('radio', { name: 'A keyword' });
    fireEvent.keyDown(first, { key: 'ArrowDown' });
    expect(screen.getByRole('radio', { name: 'A fruit' }).getAttribute('aria-checked')).toBe('true');
    fireEvent.keyDown(screen.getByRole('radio', { name: 'A fruit' }), { key: 'ArrowUp' });
    expect(screen.getByRole('radio', { name: 'A keyword' }).getAttribute('aria-checked')).toBe('true');
  });

  it('moves focus with arrow keys (wrap, up, left/right in LTR)', () => {
    render(<Harness />);
    const radios = screen.getAllByRole('radio');
    radios[0].focus();
    fireEvent.keyDown(radios[0], { key: 'ArrowDown' });
    expect(document.activeElement).toBe(radios[1]);
    fireEvent.keyDown(radios[1], { key: 'ArrowRight' });
    expect(document.activeElement).toBe(radios[2]);
    fireEvent.keyDown(radios[2], { key: 'ArrowDown' });
    expect(document.activeElement).toBe(radios[0]);
    fireEvent.keyDown(radios[0], { key: 'ArrowUp' });
    expect(document.activeElement).toBe(radios[2]);
    expect(radios[2].getAttribute('aria-checked')).toBe('true');
  });

  it('mirrors left and right arrows in Arabic RTL', () => {
    lang.current = 'ar';
    document.dir = 'rtl';
    render(<Harness />);
    const radios = screen.getAllByRole('radio');
    radios[0].focus();
    fireEvent.keyDown(radios[0], { key: 'ArrowLeft' });
    expect(document.activeElement).toBe(radios[1]);
    fireEvent.keyDown(radios[1], { key: 'ArrowRight' });
    expect(document.activeElement).toBe(radios[0]);
    expect(radios[0].getAttribute('aria-checked')).toBe('true');
  });

  it('shows per-option feedback, explanation from the attempt and review link', () => {
    const result = { ...base, is_correct: false, explanation: 'let declares a variable.', per_option_feedback: [null, 'A fruit is not code.', null], review_card_id: 7 };
    render(<Harness result={result} disabled />);
    expect(screen.getByText('A fruit is not code.')).toBeTruthy();
    expect(screen.getByText('let declares a variable.')).toBeTruthy();
    expect(screen.queryByText('from details, must not show')).toBeNull();
    const link = screen.getByRole('link', { name: en.learn.mcq.reviewCard });
    expect(link.getAttribute('href')).toBe('/learn/js?card=7');
  });

  it('uses the Arabic fields when the UI is Arabic and they are present', () => {
    lang.current = 'ar';
    const result = { ...base, is_correct: false, explanation: 'EN why', explanation_ar: 'لأن', per_option_feedback: ['en fb', null, null], per_option_feedback_ar: ['ملاحظة', null, null] };
    render(<Harness result={result} disabled />);
    expect(screen.getByText('لأن')).toBeTruthy();
    expect(screen.getByText('ملاحظة')).toBeTruthy();
    expect(screen.queryByText('EN why')).toBeNull();
  });

  it('has an empty polite live region before the result, then fills it', () => {
    const { rerender } = render(<Harness />);
    const region = screen.getByRole('status');
    expect(region.getAttribute('aria-live')).toBe('polite');
    expect(region.textContent).toBe('');
    rerender(<Harness result={{ ...base, is_correct: true, explanation: 'Because.' }} disabled />);
    expect(screen.getByRole('status')).toBe(region);
    expect(region.textContent).toContain(en.learn.mcq.correct);
    expect(region.textContent).toContain('Because.');
  });

  it('announces incorrect', () => {
    render(<Harness result={{ ...base, is_correct: false }} disabled />);
    expect(screen.getByRole('status').textContent).toContain(en.learn.mcq.incorrect);
  });

  it('links each radio to its feedback with aria-describedby', () => {
    render(<Harness result={{ ...base, is_correct: false, per_option_feedback: [null, 'Not code.', null] }} disabled />);
    const radios = screen.getAllByRole('radio');
    expect(radios[0].getAttribute('aria-describedby')).toBeNull();
    const id = radios[1].getAttribute('aria-describedby');
    expect(id).toBeTruthy();
    expect(document.getElementById(id as string)?.textContent).toBe('Not code.');
  });

  it('ignores a non-integer review id', () => {
    render(<Harness result={{ ...base, is_correct: false, review_card_id: 1.5 }} disabled />);
    expect(screen.queryByRole('link')).toBeNull();
  });

  it('drops non-string options', () => {
    const d = { ...detail, details: { options: ['A', 5, null, 'B'] } };
    render(
      <MemoryRouter>
        <McqCard slug="js" title="Pick" cardType="quiz" detail={d} choice={null} onChoice={() => {}} text="" onText={() => {}} disabled={false} result={null} />
      </MemoryRouter>,
    );
    expect(screen.getAllByRole('radio')).toHaveLength(2);
  });

  it('works without the optional fields', () => {
    render(<Harness result={{ ...base, is_correct: false }} disabled />);
    expect(screen.queryByRole('link')).toBeNull();
    expect(screen.getAllByRole('radio')).toHaveLength(3);
  });

  it('shows no review link after a correct answer', () => {
    render(<Harness result={{ ...base, is_correct: true, review_card_id: 7 }} disabled />);
    expect(screen.queryByRole('link')).toBeNull();
  });

  it('has the same learn.mcq keys in Arabic and uses logical classes', () => {
    expect(Object.keys(ar.learn.mcq).sort()).toEqual(Object.keys(en.learn.mcq).sort());
    render(<Harness result={{ ...base, is_correct: false, per_option_feedback: ['x', null, null] }} disabled />);
    const html = document.body.innerHTML;
    expect(html).toContain('text-start');
    expect(html).not.toMatch(/\b(text-left|text-right|ml-|mr-|pl-|pr-)/);
  });
});
