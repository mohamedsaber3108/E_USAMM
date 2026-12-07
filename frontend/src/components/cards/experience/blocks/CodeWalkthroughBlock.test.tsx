import { describe, it, expect, vi } from 'vitest';
import { render, screen } from '@testing-library/react';
import en from '@/i18n/en.json';
import ar from '@/i18n/ar.json';
import CodeWalkthroughBlock from './CodeWalkthroughBlock';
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

const line = (id: string, y: number, text: string) => ({ id, kind: 'text', x: 0, y, style: 'default', label: { en: text, ar: text } });
const beat = (id: string, target: string, extra: object = {}) => ({
  id, block: 'code_walkthrough', text: { en: `Look at ${target}`, ar: `انظر إلى ${target}` },
  ops: [{ op: 'highlight', target }], reveal: 'auto' as const, ...extra,
});
const spec: SceneSpec = {
  elements: [line('l2', 1, 'return a + b'), line('l1', 0, 'def add(a, b):')],
  beats: [beat('b0', 'l1'), beat('b1', 'l2'), beat('b2', 'l2')],
};

describe('CodeWalkthroughBlock', () => {
  it('lists lines top to bottom and marks only the focused line', () => {
    env.lang = 'en';
    render(<CodeWalkthroughBlock spec={spec} beatIndex={0} lang="en" reducedMotion={false} />);
    const items = screen.getAllByRole('listitem');
    expect(items.map(i => i.textContent)).toEqual(['1def add(a, b):', '2return a + b']);
    expect(screen.getByTestId('code-line-l1').getAttribute('data-focus')).toBe('true');
    expect(screen.getByTestId('code-line-l2').getAttribute('data-focus')).toBe('false');
    expect(screen.getByLabelText('Code')).toBeTruthy();
  });

  it('Arabic shows Arabic text and keeps code left to right', () => {
    env.lang = 'ar';
    render(<CodeWalkthroughBlock spec={spec} beatIndex={1} lang="ar" reducedMotion={false} />);
    expect(screen.getByText('انظر إلى l2')).toBeTruthy();
    expect(screen.getByLabelText('الشيفرة').getAttribute('dir')).toBe('ltr');
    expect(screen.getByTestId('code-line-l2').getAttribute('data-focus')).toBe('true');
  });

  it('reduced motion drops the transition class', () => {
    env.lang = 'en';
    render(<CodeWalkthroughBlock spec={spec} beatIndex={0} lang="en" reducedMotion />);
    expect(screen.getByTestId('code-walkthrough').getAttribute('data-reduced-motion')).toBe('true');
    expect(screen.getByTestId('code-line-l1').className).not.toContain('transition');
  });

  it('a line added by a later beat stays hidden until then', () => {
    const s: SceneSpec = { ...spec, beats: [spec.beats[0], { ...beat('b1', 'l2'), ops: [{ op: 'add', target: 'l2' }] }, spec.beats[2]] };
    render(<CodeWalkthroughBlock spec={s} beatIndex={0} lang="en" reducedMotion={false} />);
    expect(screen.queryByTestId('code-line-l2')).toBeNull();
  });

  it('is registered under its server name', () => {
    expect(getBlock('code_walkthrough')).not.toBe(getBlock('explainer_canvas'));
  });
});
