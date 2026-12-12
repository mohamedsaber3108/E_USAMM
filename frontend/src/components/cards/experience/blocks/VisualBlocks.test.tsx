import { describe, it, expect, vi } from 'vitest';
import { render, screen, fireEvent } from '@testing-library/react';
import en from '@/i18n/en.json';
import ar from '@/i18n/ar.json';
import { Timeline, HotspotImage, AnalogyBridge, CharacterMoment, SketchnoteSummary } from './VisualBlocks';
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
const beat = (id: string, ops: Array<{ op: string; target: string; to?: string }>) => ({
  id, block: 'timeline', text: { en: `Beat ${id}`, ar: `خطوة ${id}` }, ops, reveal: 'auto' as const,
});
const spec: SceneSpec = {
  elements: [
    el('e1', 'box', 1, 2, 'Start', 'البداية'),
    el('e2', 'box', 8, 2, 'Middle', 'المنتصف'),
    el('e3', 'box', 10, 5, 'End', 'النهاية'),
    el('t1', 'text', 1, 6, 'About start', 'عن البداية'),
    el('t2', 'text', 8, 6, 'About middle', 'عن المنتصف'),
  ],
  beats: [
    beat('b0', [{ op: 'highlight', target: 'e1' }, { op: 'add', target: 'e1' }]),
    beat('b1', [{ op: 'add', target: 'e3' }, { op: 'connect', target: 'e1', to: 'e2' }, { op: 'highlight', target: 'e2' }]),
    beat('b2', [{ op: 'highlight', target: 'e3' }]),
  ],
};
const P = (lang: 'en' | 'ar', beatIndex: number, reducedMotion = false) => ({ spec, beatIndex, lang, reducedMotion });

describe('Timeline', () => {
  it('orders events by column, marks the current one, hides later ones', () => {
    env.lang = 'en';
    const { container, rerender } = render(<Timeline {...P('en', 0)} />);
    expect(screen.queryByTestId('event-e3')).toBeNull();
    expect(Array.from(container.querySelectorAll('[data-testid^="event-"]')).map(n => n.getAttribute('data-testid'))).toEqual(['event-e1', 'event-e2']);
    expect(screen.getByTestId('event-e1').getAttribute('aria-current')).toBe('step');
    rerender(<Timeline {...P('en', 2)} />);
    expect(screen.getByTestId('event-e3').getAttribute('data-focus')).toBe('true');
    expect(screen.getByTestId('note-t1').textContent).toBe('About start');
  });

  it('Arabic list name and labels', () => {
    env.lang = 'ar';
    render(<Timeline {...P('ar', 2)} />);
    expect(screen.getByLabelText('الخط الزمني')).toBeTruthy();
    expect(screen.getByText('النهاية')).toBeTruthy();
  });

  it('reduced motion removes the transition', () => {
    env.lang = 'en';
    render(<Timeline {...P('en', 2, true)} />);
    expect(screen.getByTestId('event-e1').className).not.toContain('transition');
  });
});

describe('HotspotImage', () => {
  it('picking a spot shows its paired text, keyboard buttons report pressed', () => {
    env.lang = 'en';
    render(<HotspotImage {...P('en', 2)} />);
    expect(screen.getByTestId('hotspot-explain').textContent).toBe('End');
    fireEvent.click(screen.getByTestId('spot-e1'));
    expect(screen.getByTestId('hotspot-explain').textContent).toBe('About start');
    expect(screen.getByTestId('spot-e1').getAttribute('aria-pressed')).toBe('true');
    expect(screen.getByTestId('spot-e2').getAttribute('aria-pressed')).toBe('false');
  });

  it('a pick is cleared when the beat changes', () => {
    env.lang = 'en';
    const { rerender } = render(<HotspotImage {...P('en', 2)} />);
    fireEvent.click(screen.getByTestId('spot-e1'));
    expect(screen.getByTestId('spot-e1').getAttribute('aria-pressed')).toBe('true');
    rerender(<HotspotImage {...P('en', 1)} />);
    expect(screen.getByTestId('spot-e1').getAttribute('aria-pressed')).toBe('false');
    expect(screen.getByTestId('spot-e2').getAttribute('aria-pressed')).toBe('true');
  });

  it('shows the hint before a pick and Arabic text after', () => {
    env.lang = 'ar';
    render(<HotspotImage {...P('ar', 0)} />);
    expect(screen.getByTestId('hotspot-explain').textContent).toBe('عن البداية');
    expect(screen.getByLabelText('اختر نقطة لتعرف أكثر')).toBeTruthy();
  });

  it('spot position uses the logical start edge', () => {
    env.lang = 'en';
    render(<HotspotImage {...P('en', 2)} />);
    expect(screen.getByTestId('spot-e2').getAttribute('style')).toContain('inset-inline-start');
  });
});

describe('AnalogyBridge', () => {
  it('puts left-half elements on the everyday side and shows links from the beat that connects them', () => {
    env.lang = 'en';
    const { rerender } = render(<AnalogyBridge {...P('en', 0)} />);
    expect(screen.queryByTestId('link-e1-e2')).toBeNull();
    rerender(<AnalogyBridge {...P('en', 1)} />);
    expect(screen.getByTestId('side-everyday').textContent).toContain('Start');
    expect(screen.getByTestId('side-concept').textContent).toContain('Middle');
    expect(screen.getByTestId('link-e1-e2').textContent).toContain('Start');
    expect(screen.getByTestId('link-e1-e2').textContent).toContain('Middle');
  });

  it('Arabic side names, and reduced motion drops the link transition', () => {
    env.lang = 'ar';
    render(<AnalogyBridge {...P('ar', 1, true)} />);
    expect(screen.getByLabelText('المفهوم')).toBeTruthy();
    expect(screen.getByTestId('link-e1-e2').className).not.toContain('transition');
  });
});

describe('CharacterMoment', () => {
  it('shows the beat text and dialogue lines; character is named for screen readers', () => {
    env.lang = 'en';
    render(<CharacterMoment {...P('en', 0)} />);
    expect(screen.getByTestId('speech').textContent).toContain('Beat b0');
    expect(screen.getByTestId('line-t1').textContent).toBe('About start');
    expect(screen.getByRole('img').getAttribute('aria-label')).toBe('A friendly character is talking');
  });

  it('bounce only without reduced motion', () => {
    env.lang = 'en';
    const { rerender } = render(<CharacterMoment {...P('en', 0)} />);
    const cls = screen.getByRole('img').getAttribute('class') ?? '';
    expect(cls).toContain('animate-[bounce_1s_ease-in-out_1]');
    expect(cls).toContain('motion-reduce:animate-none');
    expect(cls).not.toContain('animate-bounce');
    rerender(<CharacterMoment {...P('en', 0, true)} />);
    expect(screen.getByRole('img').getAttribute('class')).not.toContain('animate-[');
  });

  it('Arabic text', () => {
    env.lang = 'ar';
    render(<CharacterMoment {...P('ar', 0)} />);
    expect(screen.getByTestId('speech').textContent).toContain('خطوة b0');
  });
});

describe('SketchnoteSummary', () => {
  it('lists one note per beat seen so far, with highlighted elements as tags', () => {
    env.lang = 'en';
    const { rerender } = render(<SketchnoteSummary {...P('en', 0)} />);
    expect(screen.queryByTestId('note-b1')).toBeNull();
    rerender(<SketchnoteSummary {...P('en', 2)} />);
    expect(screen.getByTestId('note-b0').textContent).toContain('Start');
    expect(screen.getByTestId('note-b1').textContent).toContain('Middle');
    expect(screen.getByTestId('note-b2').getAttribute('aria-current')).toBe('step');
    expect(screen.getByText('Your sketchnote so far')).toBeTruthy();
  });

  it('Arabic heading, and reduced motion drops the transition', () => {
    env.lang = 'ar';
    render(<SketchnoteSummary {...P('ar', 1, true)} />);
    expect(screen.getByText('ملاحظاتك المرسومة حتى الآن')).toBeTruthy();
    expect(screen.getByTestId('note-b0').className).not.toContain('transition');
  });
});

describe('registry', () => {
  it('each block is registered under its server name', () => {
    const plain = getBlock('explainer_canvas');
    const lazies = ['timeline', 'hotspot_image', 'analogy_bridge', 'character_moment', 'sketchnote_summary'].map(getBlock);
    lazies.forEach(b => expect(b).not.toBe(plain));
    expect(new Set(lazies).size).toBe(5);
  });
});
