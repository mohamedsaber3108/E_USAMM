import { describe, it, expect, vi } from 'vitest';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import { Suspense } from 'react';
import en from '@/i18n/en.json';
import ar from '@/i18n/ar.json';
import registry from './registry.json';
import { blockNames, getBlock } from './index';
import { ExpertTip, CommonMistake, SourceNote, PersonaCard } from './CalloutBlocks';
import { MetricPanel, AnnotatedChart, TradeoffMatrix } from './DataElementBlocks';
import { ToggleCompare, LayeredZoom, TimelineScrub, ConversationSim, DocumentAnnotate } from './InteractiveBlocks';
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

const p = (en: string, arText: string) => ({ en, ar: arText });
const alt = { alt: p('Alt text', 'نص بديل'), fallback: p('Fallback caption', 'وصف بديل') };

function props(block: string, data: Record<string, unknown> | undefined, lang: 'en' | 'ar' = 'en', beatIndex = 0, reducedMotion = false): BlockProps {
  const beat = (id: string) => ({ id, block, text: p(`Beat ${id}`, `خطوة ${id}`), ops: [], reveal: 'auto' as const, data });
  const spec: SceneSpec = { elements: [], beats: [beat('b0'), beat('b1'), beat('b2')] };
  env.lang = lang;
  return { spec, beatIndex, lang, reducedMotion };
}

describe('registry', () => {
  it('registry.json lists exactly the names the frontend renders', () => {
    expect([...blockNames].sort()).toEqual([...registry.blocks].sort());
    expect(new Set(registry.blocks).size).toBe(registry.blocks.length);
  });

  it('an unknown name falls back to the plain block, and inherited names are not blocks', () => {
    expect(getBlock('no_such_block')).toBe(getBlock('explainer_canvas'));
    expect(getBlock('constructor')).toBe(getBlock('explainer_canvas'));
    expect(getBlock('metric_panel')).not.toBe(getBlock('explainer_canvas'));
  });

  it('every registered block loads through the lazy registry', async () => {
    const Block = getBlock('expert_tip');
    render(
      <Suspense fallback="loading">
        <Block {...props('expert_tip', { text: p('Tip body', 'نص النصيحة'), ...alt })} />
      </Suspense>,
    );
    await waitFor(() => expect(screen.getByText('Tip body')).toBeTruthy());
  });
});

const CASES: Array<[string, (b: BlockProps) => JSX.Element, Record<string, unknown>]> = [
  ['expert_tip', ExpertTip, { text: p('Tip body', 'نص النصيحة') }],
  ['common_mistake', CommonMistake, { text: p('Mistake body', 'نص الخطأ') }],
  ['source_note', SourceNote, { source: 'WHO 2023' }],
  ['persona_card', PersonaCard, { persona: p('Salma, buyer', 'سلمى، مشترية'), goals: [p('Save time', 'توفير الوقت')], pains: [p('Slow checkout', 'دفع بطيء')] }],
  ['metric_panel', MetricPanel, { metrics: [{ label: p('Latency', 'التأخير'), values: ['200', '80'], unit: 'ms' }] }],
  ['annotated_chart', AnnotatedChart, { data: [{ label: p('Jan', 'يناير'), value: 3 }, { label: p('Feb', 'فبراير'), value: 6 }], annotations: [{ at: 1, text: p('Sales doubled', 'تضاعفت المبيعات') }] }],
  ['tradeoff_matrix', TradeoffMatrix, { criteria: [{ label: p('Cost', 'التكلفة'), weight: 2 }, { label: p('Speed', 'السرعة'), weight: 1 }], options: [{ label: p('A', 'أ'), scores: [3, 1] }, { label: p('B', 'ب'), scores: [1, 5] }] }],
  ['toggle_compare', ToggleCompare, { variants: [{ label: p('Without cache', 'بدون ذاكرة'), text: p('Slow path', 'مسار بطيء') }, { label: p('With cache', 'مع ذاكرة'), text: p('Fast path', 'مسار سريع') }] }],
  ['layered_zoom', LayeredZoom, { levels: [{ title: p('Company', 'الشركة'), text: p('Whole company', 'الشركة كلها') }, { title: p('Team', 'الفريق'), text: p('One team', 'فريق واحد') }] }],
  ['timeline_scrub', TimelineScrub, { events: [{ when: '1990', title: p('Start', 'البداية') }, { when: '2000', title: p('Growth', 'النمو') }] }],
  ['conversation_sim', ConversationSim, { turns: [{ who: 'them', text: p('Hello', 'مرحبا') }, { who: 'you', text: p('Hi there', 'أهلا بك') }] }],
  ['document_annotate', DocumentAnnotate, { document: p('Pay within 30 days', 'ادفع خلال 30 يوما'), notes: [{ mark: p('30 days', '30 يوما'), text: p('Short deadline', 'موعد قصير') }] }],
];

describe.each(CASES)('%s', (name, Comp, data) => {
  const full = { ...data, ...alt };

  it('renders English and Arabic text with RTL only in Arabic', () => {
    const { container, unmount } = render(<Comp {...props(name, full, 'en')} />);
    expect(screen.getByTestId(`element-${name}`).getAttribute('dir')).toBe('ltr');
    expect(screen.getByTestId('element-' + name).textContent).toContain('Beat b0');
    expect(container.querySelector('[data-testid="element-fallback"]')).toBeNull();
    unmount();
    render(<Comp {...props(name, full, 'ar')} />);
    expect(screen.getByTestId(`element-${name}`).getAttribute('dir')).toBe('rtl');
    expect(screen.getByTestId(`element-${name}`).textContent).toContain('خطوة b0');
  });

  it('shows the fallback caption when the data is missing or the wrong shape', () => {
    const { unmount } = render(<Comp {...props(name, undefined)} />);
    expect(screen.getByTestId('element-fallback')).toBeTruthy();
    unmount();
    render(<Comp {...props(name, { ...alt, junk: 5 })} />);
    expect(screen.getByTestId('element-fallback').textContent).toBe('Fallback caption');
  });

  it('exposes alt text and honours reduced motion', () => {
    render(<Comp {...props(name, full, 'en', 0, true)} />);
    expect(screen.getByLabelText('Alt text')).toBeTruthy();
    expect(screen.getByTestId(`element-${name}`).getAttribute('data-reduced-motion')).toBe('true');
  });

  it('never turns text into markup', () => {
    const evil = JSON.parse(JSON.stringify(full).replace(/Tip body|Mistake body|WHO 2023|Slow path|Hello/g, '<img src=x onerror=alert(1)>'));
    const { container } = render(<Comp {...props(name, evil)} />);
    expect(container.querySelector('img')).toBeNull();
  });
});

describe('behaviour', () => {
  it('metric_panel value follows the beat and keeps the last value', () => {
    const d = { ...alt, metrics: [{ label: p('Latency', 'التأخير'), values: ['200', '80'] }] };
    const { unmount } = render(<MetricPanel {...props('metric_panel', d, 'en', 0)} />);
    expect(screen.getByTestId('metric-0').textContent).toBe('200');
    unmount();
    render(<MetricPanel {...props('metric_panel', d, 'en', 2)} />);
    expect(screen.getByTestId('metric-0').textContent).toBe('80');
  });

  it('annotated_chart marks the bar and shows the note', () => {
    const [, , d] = CASES[5];
    render(<AnnotatedChart {...props('annotated_chart', { ...d, ...alt }, 'en', 0)} />);
    expect(screen.getByTestId('chart-bar-1').getAttribute('data-marked')).toBe('true');
    expect(screen.getByTestId('chart-bar-0').getAttribute('data-marked')).toBe('false');
    expect(screen.getByText('Sales doubled')).toBeTruthy();
  });

  it('tradeoff_matrix totals change when a weight changes', () => {
    const [, , d] = CASES[6];
    render(<TradeoffMatrix {...props('tradeoff_matrix', { ...d, ...alt })} />);
    expect(screen.getByTestId('total-0').textContent).toBe('7');
    expect(screen.getByTestId('total-1').textContent).toBe('7');
    fireEvent.change(screen.getByLabelText('Weight for Cost'), { target: { value: '0' } });
    expect(screen.getByTestId('total-0').textContent).toBe('1');
    expect(screen.getByTestId('total-1').textContent).toBe('5');
  });

  it('toggle_compare switches the text', () => {
    const [, , d] = CASES[7];
    render(<ToggleCompare {...props('toggle_compare', { ...d, ...alt })} />);
    expect(screen.getByTestId('variant-text').textContent).toBe('Slow path');
    fireEvent.click(screen.getByTestId('variant-1'));
    expect(screen.getByTestId('variant-text').textContent).toBe('Fast path');
  });

  it('layered_zoom follows the beat and the buttons, with breadcrumbs', () => {
    const [, , d] = CASES[8];
    render(<LayeredZoom {...props('layered_zoom', { ...d, ...alt }, 'en', 0)} />);
    expect(screen.getByTestId('zoom-text').textContent).toBe('Whole company');
    expect((screen.getByTestId('zoom-out') as HTMLButtonElement).disabled).toBe(true);
    fireEvent.click(screen.getByTestId('zoom-in'));
    expect(screen.getByTestId('zoom-text').textContent).toBe('One team');
    expect(screen.getByTestId('crumb-1')).toBeTruthy();
  });

  it('timeline_scrub moves with the range input', () => {
    const [, , d] = CASES[9];
    render(<TimelineScrub {...props('timeline_scrub', { ...d, ...alt })} />);
    fireEvent.change(screen.getByLabelText('Timeline position'), { target: { value: '1' } });
    expect(screen.getByTestId('timeline-current').textContent).toContain('2000');
  });

  it('conversation_sim reveals one message at a time', () => {
    const [, , d] = CASES[10];
    render(<ConversationSim {...props('conversation_sim', { ...d, ...alt })} />);
    expect(screen.queryByTestId('turn-1')).toBeNull();
    fireEvent.click(screen.getByTestId('next-turn'));
    expect(screen.getByTestId('turn-1').getAttribute('data-who')).toBe('you');
    expect(screen.queryByTestId('next-turn')).toBeNull();
  });

  it('document_annotate marks the phrase of the open note, in Arabic too', () => {
    const [, , d] = CASES[11];
    render(<DocumentAnnotate {...props('document_annotate', { ...d, ...alt }, 'ar')} />);
    fireEvent.click(screen.getByTestId('note-btn-0'));
    expect(screen.getByTestId('document-mark').textContent).toBe('30 يوما');
    expect(screen.getByTestId('note-text').textContent).toBe('موعد قصير');
  });
});
