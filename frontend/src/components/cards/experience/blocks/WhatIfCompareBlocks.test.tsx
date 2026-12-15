import { describe, it, expect, vi } from 'vitest';
import { render, screen, fireEvent } from '@testing-library/react';
import en from '@/i18n/en.json';
import ar from '@/i18n/ar.json';
import { WhatIfSlider, CompareSplit } from './WhatIfCompareBlocks';
import { getBlock } from './index';
import type { SceneSpec } from '../types';

const env = vi.hoisted(() => ({ lang: 'en' }));
vi.mock('react-i18next', () => ({
  useTranslation: () => ({
    t: (key: string, opts?: Record<string, unknown>) => {
      const dict = env.lang === 'ar' ? ar : en;
      const v = key.split('.').reduce<unknown>((o, k) => (o as Record<string, unknown>)?.[k], dict);
      if (typeof v !== 'string') return key;
      return v.replace(/\{\{(\w+)\}\}/g, (_m, k) => String(opts?.[k] ?? ''));
    },
  }),
}));

const el = (id: string, kind: string, x: number, y: number, style: string, en: string, arText: string) => ({ id, kind, x, y, style, label: { en, ar: arText } });
const beat = (id: string, ops: Array<{ op: string; target: string }>) => ({
  id, block: 'what_if_slider', text: { en: `Beat ${id}`, ar: `خطوة ${id}` }, ops, reveal: 'auto' as const,
});
const spec: SceneSpec = {
  elements: [
    el('up', 'box', 0, 4, 'success', 'Demand', 'الطلب'),
    el('down', 'box', 1, 4, 'danger', 'Cost', 'التكلفة'),
    el('flat', 'box', 7, 4, 'default', 'Fixed', 'ثابت'),
    el('late', 'box', 8, 4, 'default', 'Later', 'لاحقا'),
    el('note', 'text', 0, 7, 'default', 'A note', 'ملاحظة'),
  ],
  beats: [
    beat('b0', [{ op: 'highlight', target: 'up' }]),
    beat('b1', [{ op: 'add', target: 'late' }]),
  ],
};
const heights = (c: HTMLElement) => Array.from(c.querySelectorAll('[data-height]')).map(n => Number(n.getAttribute('data-height')));

describe('WhatIfSlider', () => {
  it('slider moves success bars up and danger bars down, others stay', () => {
    env.lang = 'en';
    const { container } = render(<WhatIfSlider spec={spec} beatIndex={0} lang="en" reducedMotion={false} />);
    expect(heights(container)).toEqual([50, 50, 50]);
    fireEvent.change(screen.getByTestId('what-if-input'), { target: { value: '100' } });
    expect(heights(container)).toEqual([75, 25, 50]);
    expect(screen.getByTestId('what-if-value').textContent).toBe('100%');
    fireEvent.change(screen.getByTestId('what-if-input'), { target: { value: '0' } });
    expect(heights(container)).toEqual([25, 75, 50]);
  });

  it('hides an element until the beat that adds it, and shows notes', () => {
    env.lang = 'en';
    const { rerender } = render(<WhatIfSlider spec={spec} beatIndex={0} lang="en" reducedMotion={false} />);
    expect(screen.queryByTestId('whatif-bar-late')).toBeNull();
    expect(screen.getByTestId('whatif-note-note').textContent).toBe('A note');
    rerender(<WhatIfSlider spec={spec} beatIndex={1} lang="en" reducedMotion={false} />);
    expect(screen.getByTestId('whatif-bar-late')).toBeTruthy();
  });

  it('slider has a label and a spoken value, in Arabic too', () => {
    env.lang = 'ar';
    render(<WhatIfSlider spec={spec} beatIndex={0} lang="ar" reducedMotion={false} />);
    const input = screen.getByLabelText('ماذا لو؟ حرّك المؤشر');
    expect(input.getAttribute('aria-valuetext')).toBe('50 بالمئة');
    expect(screen.getByText('الطلب')).toBeTruthy();
  });

  it('reduced motion removes the bar transition', () => {
    env.lang = 'en';
    const { container } = render(<WhatIfSlider spec={spec} beatIndex={0} lang="en" reducedMotion />);
    expect(container.querySelector('[data-height]')?.className).not.toContain('transition');
  });
});

describe('CompareSplit', () => {
  it('splits elements by grid half and the divider changes the widths', () => {
    env.lang = 'en';
    render(<CompareSplit spec={spec} beatIndex={0} lang="en" reducedMotion={false} />);
    expect(screen.getByTestId('compare-a').textContent).toContain('Demand');
    expect(screen.getByTestId('compare-a').textContent).not.toContain('Fixed');
    expect(screen.getByTestId('compare-b').textContent).toContain('Fixed');
    expect(screen.queryByTestId('compare-el-late')).toBeNull();
    expect(screen.getByTestId('compare-el-up').getAttribute('data-focus')).toBe('true');
    fireEvent.change(screen.getByTestId('compare-divider'), { target: { value: '70' } });
    expect(screen.getByTestId('compare-a').style.width).toBe('70%');
    expect(screen.getByTestId('compare-b').style.width).toBe('30%');
  });

  it('Arabic shows Arabic side names and an accessible divider', () => {
    env.lang = 'ar';
    render(<CompareSplit spec={spec} beatIndex={0} lang="ar" reducedMotion />);
    expect(screen.getByLabelText('قبل')).toBeTruthy();
    expect(screen.getByLabelText('حرّك الفاصل بين قبل وبعد').getAttribute('aria-valuetext')).toBe('قبل يأخذ 50 بالمئة');
    expect(screen.getByTestId('compare-split').getAttribute('data-reduced-motion')).toBe('true');
  });

  it('both blocks are registered under their server names', () => {
    expect(getBlock('what_if_slider')).not.toBe(getBlock('explainer_canvas'));
    expect(getBlock('compare_split')).not.toBe(getBlock('what_if_slider'));
  });
});
