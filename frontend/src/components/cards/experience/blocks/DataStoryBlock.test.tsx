import { describe, it, expect, vi } from 'vitest';
import { render, screen } from '@testing-library/react';
import en from '@/i18n/en.json';
import ar from '@/i18n/ar.json';
import DataStoryBlock from './DataStoryBlock';
import { getBlock } from './index';
import type { SceneSpec } from '../types';

const env = vi.hoisted(() => ({ lang: 'en' }));
vi.mock('react-i18next', () => ({
  useTranslation: () => ({
    t: (key: string) => {
      const dict = env.lang === 'ar' ? ar : en;
      const v = key.split('.').reduce<unknown>((o, k) => (o as Record<string, unknown>)?.[k], dict);
      return typeof v === 'string' ? v : key;
    },
  }),
}));

const el = (id: string, kind: string, x: number, y: number, en: string, arText: string) => ({ id, kind, x, y, style: 'primary', label: { en, ar: arText } });
const beat = (id: string, ops: Array<{ op: string; target: string }>) => ({
  id, block: 'data_story', text: { en: `Beat ${id}`, ar: `خطوة ${id}` }, ops, reveal: 'auto' as const,
});
const spec: SceneSpec = {
  elements: [
    el('q1', 'box', 0, 4, 'Q1', 'الربع 1'),
    el('q2', 'box', 1, 0, 'Q2', 'الربع 2'),
    el('n1', 'text', 0, 7, 'Sales doubled', 'تضاعفت المبيعات'),
  ],
  beats: [
    beat('b0', [{ op: 'highlight', target: 'q1' }]),
    beat('b1', [{ op: 'add', target: 'q2' }, { op: 'pulse', target: 'q2' }]),
    beat('b2', [{ op: 'highlight', target: 'q2' }]),
  ],
};

describe('DataStoryBlock', () => {
  it('shows a bar only from the beat that adds it', () => {
    env.lang = 'en';
    const { rerender } = render(<DataStoryBlock spec={spec} beatIndex={0} lang="en" reducedMotion={false} />);
    expect(screen.getByTestId('bar-q1').getAttribute('data-focus')).toBe('true');
    expect(screen.queryByTestId('bar-q2')).toBeNull();
    rerender(<DataStoryBlock spec={spec} beatIndex={1} lang="en" reducedMotion={false} />);
    expect(screen.getByTestId('bar-q2').getAttribute('data-focus')).toBe('true');
    expect(screen.getByTestId('bar-q1').getAttribute('data-focus')).toBe('false');
  });

  it('bar height follows the grid row, and text elements become notes', () => {
    env.lang = 'en';
    const { container } = render(<DataStoryBlock spec={spec} beatIndex={2} lang="en" reducedMotion={false} />);
    const heights = Array.from(container.querySelectorAll('[data-height]')).map(n => n.getAttribute('data-height'));
    expect(heights).toEqual(['50', '100']);
    expect(screen.getByTestId('note-n1').textContent).toBe('Sales doubled');
  });

  it('Arabic shows Arabic labels and list name', () => {
    env.lang = 'ar';
    render(<DataStoryBlock spec={spec} beatIndex={2} lang="ar" reducedMotion={false} />);
    expect(screen.getByText('الربع 2')).toBeTruthy();
    expect(screen.getByLabelText('قصة البيانات')).toBeTruthy();
    expect(screen.getByText('تضاعفت المبيعات')).toBeTruthy();
  });

  it('reduced motion removes the bar transition', () => {
    env.lang = 'en';
    const { container } = render(<DataStoryBlock spec={spec} beatIndex={2} lang="en" reducedMotion />);
    expect(container.querySelector('[data-height]')?.className).not.toContain('transition');
    expect(screen.getByTestId('data-story').getAttribute('data-reduced-motion')).toBe('true');
  });

  it('is registered under its server name', () => {
    expect(getBlock('data_story')).not.toBe(getBlock('explainer_canvas'));
  });
});
