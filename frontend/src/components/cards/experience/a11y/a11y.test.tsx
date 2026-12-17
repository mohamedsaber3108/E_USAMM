import { describe, it, expect, vi } from 'vitest';
import { render, screen, fireEvent } from '@testing-library/react';
import en from '@/i18n/en.json';
import ar from '@/i18n/ar.json';
import { expectNoAxeViolations, axeViolations, formatViolations } from '@/test/axe';
import { nextIndex } from './arrowKeys';
import { DescriptionRegion } from './DescriptionRegion';
import { ToggleCompare, LayeredZoom, TimelineScrub, ConversationSim, DocumentAnnotate } from '../blocks/InteractiveBlocks';
import { ExpertTip, SourceNote } from '../blocks/CalloutBlocks';
import { MetricPanel, TradeoffMatrix } from '../blocks/DataElementBlocks';
import type { BlockProps, SceneSpec } from '../types';

const env = vi.hoisted(() => ({ lang: 'en' }));
vi.mock('react-i18next', () => ({
  useTranslation: () => ({
    t: (key: string, opts?: Record<string, string>) => {
      const dict = env.lang === 'ar' ? ar : en;
      const v = key.split('.').reduce<unknown>((o, k) => (o as Record<string, unknown>)?.[k], dict);
      return typeof v === 'string' ? v.replace(/\{\{(\w+)\}\}/g, (_m, k) => opts?.[k] ?? '') : key;
    },
  }),
}));

const p = (e: string, a: string) => ({ en: e, ar: a });
const alt = { alt: p('Alt text', 'نص بديل'), fallback: p('Fallback caption', 'وصف بديل') };

function props(block: string, data: Record<string, unknown>, lang: 'en' | 'ar'): BlockProps {
  env.lang = lang;
  const spec: SceneSpec = {
    elements: [],
    beats: [{ id: 'b0', block, text: p('Beat b0', 'خطوة b0'), ops: [], reveal: 'auto', data: { ...data, ...alt } }],
  };
  return { spec, beatIndex: 0, lang, reducedMotion: false };
}

// Contrast is not checked here: jsdom cannot compute it (see frontend/src/test/axe.ts).
const CASES: Array<[string, (b: BlockProps) => JSX.Element, Record<string, unknown>]> = [
  ['expert_tip', ExpertTip, { text: p('Tip body', 'نص النصيحة') }],
  ['source_note', SourceNote, { source: 'WHO 2023' }],
  ['metric_panel', MetricPanel, { metrics: [{ label: p('Latency', 'التأخير'), values: ['200', '80'], unit: 'ms' }] }],
  ['tradeoff_matrix', TradeoffMatrix, { criteria: [{ label: p('Cost', 'التكلفة'), weight: 2 }, { label: p('Speed', 'السرعة'), weight: 1 }], options: [{ label: p('A', 'أ'), scores: [3, 1] }, { label: p('B', 'ب'), scores: [1, 5] }] }],
  ['toggle_compare', ToggleCompare, { variants: [{ label: p('Without cache', 'بدون ذاكرة'), text: p('Slow path', 'مسار بطيء') }, { label: p('With cache', 'مع ذاكرة'), text: p('Fast path', 'مسار سريع') }] }],
  ['layered_zoom', LayeredZoom, { levels: [{ title: p('Company', 'الشركة'), text: p('Whole company', 'الشركة كلها') }, { title: p('Team', 'الفريق'), text: p('One team', 'فريق واحد') }] }],
  ['timeline_scrub', TimelineScrub, { events: [{ when: '1990', title: p('Start', 'البداية') }, { when: '2000', title: p('Growth', 'النمو') }] }],
  ['conversation_sim', ConversationSim, { turns: [{ who: 'them', text: p('Hello', 'مرحبا') }, { who: 'you', text: p('Hi there', 'أهلا بك') }] }],
  ['document_annotate', DocumentAnnotate, { document: p('Pay within 30 days', 'ادفع خلال 30 يوما'), notes: [{ mark: p('30 days', '30 يوما'), text: p('Short deadline', 'موعد قصير') }] }],
];

describe.each(CASES)('axe: %s', (name, Comp, data) => {
  it.each(['en', 'ar'] as const)('has no axe violations in %s', async lang => {
    const { container } = render(<Comp {...props(name, data, lang)} />);
    await expectNoAxeViolations(container);
  });
});

describe('axe helper', () => {
  it('fails with the rule id and the node target', async () => {
    const { container } = render(<img src="x.png" />);
    const found = await axeViolations(container);
    expect(found.map(v => v.id)).toContain('image-alt');
    expect(formatViolations(found)).toContain('img');
    await expect(expectNoAxeViolations(container)).rejects.toThrow(/image-alt/);
  });
});

describe('nextIndex', () => {
  it('steps with arrows and clamps at the ends', () => {
    expect(nextIndex('ArrowRight', 0, 3, false)).toBe(1);
    expect(nextIndex('ArrowRight', 2, 3, false)).toBe(2);
    expect(nextIndex('ArrowLeft', 0, 3, false)).toBe(0);
    expect(nextIndex('Home', 2, 3, false)).toBe(0);
    expect(nextIndex('End', 0, 3, false)).toBe(2);
    expect(nextIndex('a', 0, 3, false)).toBeNull();
    expect(nextIndex('ArrowRight', 0, 0, false)).toBeNull();
  });

  it('mirrors left and right in RTL', () => {
    expect(nextIndex('ArrowLeft', 0, 3, true)).toBe(1);
    expect(nextIndex('ArrowRight', 1, 3, true)).toBe(0);
  });
});

describe('keyboard path', () => {
  it.each(['en', 'ar'] as const)('toggle_compare: arrow key picks the next variant and moves focus (%s)', lang => {
    const d = CASES[4][2];
    render(<ToggleCompare {...props('toggle_compare', d, lang)} />);
    const first = screen.getByTestId('variant-0');
    first.focus();
    fireEvent.keyDown(first, { key: lang === 'ar' ? 'ArrowLeft' : 'ArrowRight' });
    expect(screen.getByTestId('variant-1').getAttribute('aria-pressed')).toBe('true');
    expect(document.activeElement).toBe(screen.getByTestId('variant-1'));
  });
});

describe('DescriptionRegion', () => {
  it('is a polite live region with the right direction, and empty text renders nothing', () => {
    const { container, rerender } = render(<DescriptionRegion text="وصف" lang="ar" />);
    const el = screen.getByTestId('a11y-description');
    expect(el.getAttribute('aria-live')).toBe('polite');
    expect(el.getAttribute('dir')).toBe('rtl');
    rerender(<DescriptionRegion text="" lang="en" />);
    expect(container.firstChild).toBeNull();
  });

  it('is part of every ready element block and shows the description as plain text', () => {
    render(<ExpertTip {...props('expert_tip', { text: p('<b>x</b>', 'س') }, 'en')} />);
    expect(screen.getByTestId('a11y-description').textContent).toBe('Alt text');
  });
});
