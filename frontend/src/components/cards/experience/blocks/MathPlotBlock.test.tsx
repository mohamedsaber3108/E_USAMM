import { describe, it, expect, vi } from 'vitest';
import { render, screen } from '@testing-library/react';
import en from '@/i18n/en.json';
import ar from '@/i18n/ar.json';
import MathPlotBlock from './MathPlotBlock';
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

const pt = (id: string, x: number, y: number, en: string, arText: string) => ({ id, kind: 'circle', x, y, style: 'primary', label: { en, ar: arText } });
const beat = (id: string, ops: Array<{ op: string; target: string; to?: string }>) => ({
  id, block: 'math_plot', text: { en: `Beat ${id}`, ar: `خطوة ${id}` }, ops, reveal: 'auto' as const,
});
const spec: SceneSpec = {
  elements: [pt('p1', 1, 6, 'A', 'أ'), pt('p2', 6, 2, 'B', 'ب'), pt('p3', 10, 1, 'C', 'ج')],
  beats: [
    beat('b0', [{ op: 'highlight', target: 'p1' }]),
    beat('b1', [{ op: 'connect', target: 'p1', to: 'p2' }, { op: 'pulse', target: 'p2' }]),
    beat('b2', [{ op: 'add', target: 'p3' }]),
  ],
};

describe('MathPlotBlock', () => {
  it('draws points and marks the focused one', () => {
    env.lang = 'en';
    render(<MathPlotBlock spec={spec} beatIndex={0} lang="en" reducedMotion={false} />);
    expect(screen.getByTestId('plot-el-p1').getAttribute('data-focus')).toBe('true');
    expect(screen.getByTestId('plot-el-p2').getAttribute('data-focus')).toBe('false');
    expect(screen.queryByTestId('plot-el-p3')).toBeNull(); // added in beat 3
    expect(screen.getByRole('img').getAttribute('aria-label')).toBe('Plot: Beat b0');
  });

  it('draws a line once a connect op has played, and keeps it after', () => {
    env.lang = 'en';
    const { rerender } = render(<MathPlotBlock spec={spec} beatIndex={0} lang="en" reducedMotion={false} />);
    expect(screen.queryByTestId('plot-line-p1-p2')).toBeNull();
    rerender(<MathPlotBlock spec={spec} beatIndex={1} lang="en" reducedMotion={false} />);
    expect(screen.getByTestId('plot-line-p1-p2')).toBeTruthy();
    rerender(<MathPlotBlock spec={spec} beatIndex={2} lang="en" reducedMotion={false} />);
    expect(screen.getByTestId('plot-line-p1-p2')).toBeTruthy();
    expect(screen.getByTestId('plot-el-p3')).toBeTruthy();
  });

  it('Arabic uses Arabic labels and the plot stays left to right', () => {
    env.lang = 'ar';
    render(<MathPlotBlock spec={spec} beatIndex={0} lang="ar" reducedMotion={false} />);
    expect(screen.getByText('أ')).toBeTruthy();
    expect(screen.getByTestId('plot-frame').getAttribute('dir')).toBe('ltr');
    expect(screen.getByRole('img').getAttribute('aria-label')).toBe('رسم بياني: خطوة b0');
  });

  it('reduced motion removes the point transition', () => {
    env.lang = 'en';
    const { container } = render(<MathPlotBlock spec={spec} beatIndex={0} lang="en" reducedMotion />);
    expect(container.querySelector('circle')?.getAttribute('class') ?? '').not.toContain('transition');
    expect(screen.getByTestId('math-plot').getAttribute('data-reduced-motion')).toBe('true');
  });

  it('is registered under its server name', () => {
    expect(getBlock('math_plot')).not.toBe(getBlock('explainer_canvas'));
  });
});
