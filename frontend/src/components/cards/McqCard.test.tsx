import { describe, it, expect, vi } from 'vitest';
import { render, screen, fireEvent } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { useState } from 'react';
import en from '@/i18n/en.json';
import ar from '@/i18n/ar.json';
import McqCard from './McqCard';
import type { CardRendererProps } from './types';

vi.mock('react-i18next', () => ({
  useTranslation: () => ({
    t: (key: string) => {
      const v = key.split('.').reduce<unknown>((o, k) => (o as Record<string, unknown>)?.[k], en);
      return typeof v === 'string' ? v : key;
    },
    i18n: { language: 'en' },
  }),
}));

const detail = {
  id: 1, card_id: 'q1', title: 'Pick', title_ar: '', type: 'quiz' as const, variant: 'mcq', phase: null,
  content: 'What is let?', content_ar: '',
  details: { options: ['A keyword', 'A fruit', 'A color'], explanation: 'let declares a variable.' },
  details_ar: {},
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

  it('shows per-option feedback, explanation and review link from the attempt result', () => {
    const result = { ...base, is_correct: false, per_option_feedback: [null, 'A fruit is not code.', null], review_card_id: 7 };
    render(<Harness result={result} disabled />);
    expect(screen.getByText('A fruit is not code.')).toBeTruthy();
    expect(screen.getByText('let declares a variable.')).toBeTruthy();
    const link = screen.getByRole('link', { name: en.learn.mcq.reviewCard });
    expect(link.getAttribute('href')).toBe('/learn/js?card=7');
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
