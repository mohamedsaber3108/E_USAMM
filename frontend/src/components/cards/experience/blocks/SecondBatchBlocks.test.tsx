import { describe, it, expect, vi } from 'vitest';
import { render, screen, fireEvent } from '@testing-library/react';
import en from '@/i18n/en.json';
import ar from '@/i18n/ar.json';
import { ScaleStepper, FailureInjector, DecisionTree, FrameworkBuilder, SelfExplanation, ConfidenceSlider, CodeTraceStepper } from './SecondBatchBlocks';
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

function props(block: string, data: Record<string, unknown> | undefined, lang: 'en' | 'ar' = 'en', reducedMotion = false): BlockProps {
  const beat = (id: string) => ({ id, block, text: p(`Beat ${id}`, `خطوة ${id}`), ops: [], reveal: 'auto' as const, data });
  const spec: SceneSpec = { elements: [], beats: [beat('b0'), beat('b1')] };
  env.lang = lang;
  return { spec, beatIndex: 0, lang, reducedMotion };
}

const CASES: Array<[string, (b: BlockProps) => JSX.Element, Record<string, unknown>]> = [
  ['scale_stepper', ScaleStepper, { levels: [{ label: p('1 user', 'مستخدم'), text: p('One box', 'خادم واحد') }, { label: p('1M users', 'مليون'), text: p('Many boxes', 'خوادم كثيرة') }] }],
  ['failure_injector', FailureInjector, { components: [{ label: p('DB', 'قاعدة'), effect: p('No saves', 'لا حفظ') }, { label: p('Cache', 'ذاكرة'), effect: p('Slower', 'أبطأ') }] }],
  ['decision_tree', DecisionTree, { nodes: [{ id: 'a', text: p('Urgent?', 'عاجل؟'), yes: 'b', no: 'c' }, { id: 'b', text: p('Do it now', 'افعل الآن') }, { id: 'c', text: p('Plan it', 'خطط') }] }],
  ['framework_builder', FrameworkBuilder, { pieces: [{ label: p('Plan', 'خطة'), text: p('Decide', 'قرر') }, { label: p('Do', 'نفذ'), text: p('Act', 'تصرف') }, { label: p('Check', 'راجع'), text: p('Measure', 'قس') }] }],
  ['self_explanation', SelfExplanation, { prompt: p('Explain it', 'اشرحها') }],
  ['confidence_slider', ConfidenceSlider, { prompt: p('How sure?', 'ما ثقتك؟') }],
  ['code_trace_stepper', CodeTraceStepper, { steps: [{ code: 'x = 1', note: p('Set x', 'عيّن س') }, { code: 'x += 1', note: p('Add one', 'أضف واحدا') }] }],
];

describe.each(CASES)('%s', (name, Comp, data) => {
  const full = { ...data, ...alt };

  it('renders English and Arabic text with RTL only in Arabic', () => {
    const { container, unmount } = render(<Comp {...props(name, full, 'en')} />);
    expect(screen.getByTestId(`element-${name}`).getAttribute('dir')).toBe('ltr');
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
    render(<Comp {...props(name, full, 'en', true)} />);
    expect(screen.getByLabelText('Alt text')).toBeTruthy();
    expect(screen.getByTestId(`element-${name}`).getAttribute('data-reduced-motion')).toBe('true');
  });

  it('never turns text into markup', () => {
    const evil = JSON.parse(JSON.stringify(full).replace(/One box|No saves|Do it now|Decide|Explain it|How sure\?|Set x/g, '<img src=x onerror=alert(1)>'));
    const { container } = render(<Comp {...props(name, evil)} />);
    expect(container.querySelector('img')).toBeNull();
  });
});

describe('behaviour', () => {
  it('scale_stepper moves between levels and fills the bar', () => {
    render(<ScaleStepper {...props('scale_stepper', { ...CASES[0][2], ...alt })} />);
    expect(screen.getByTestId('scale-text').textContent).toContain('One box');
    expect((screen.getByTestId('scale-down') as HTMLButtonElement).disabled).toBe(true);
    fireEvent.click(screen.getByTestId('scale-up'));
    expect(screen.getByTestId('scale-text').textContent).toContain('Many boxes');
    expect(screen.getByTestId('scale-bar-1').getAttribute('data-on')).toBe('true');
    expect((screen.getByTestId('scale-up') as HTMLButtonElement).disabled).toBe(true);
  });

  it('failure_injector shows the effect of the failed part and clears it', () => {
    render(<FailureInjector {...props('failure_injector', { ...CASES[1][2], ...alt })} />);
    expect(screen.getByTestId('failure-effect').textContent).toBe('Pick a part to make it fail.');
    fireEvent.click(screen.getByTestId('part-0'));
    expect(screen.getByTestId('failure-effect').textContent).toBe('No saves');
    expect(screen.getByTestId('part-0').getAttribute('data-failed')).toBe('true');
    fireEvent.click(screen.getByTestId('part-0'));
    expect(screen.getByTestId('failure-effect').textContent).toBe('Pick a part to make it fail.');
  });

  it('decision_tree follows the answers to a leaf and can restart', () => {
    render(<DecisionTree {...props('decision_tree', { ...CASES[2][2], ...alt })} />);
    fireEvent.click(screen.getByTestId('tree-no'));
    expect(screen.getByTestId('tree-step-1').textContent).toContain('Plan it');
    expect(screen.queryByTestId('tree-yes')).toBeNull();
    fireEvent.click(screen.getByTestId('tree-restart'));
    expect(screen.queryByTestId('tree-step-1')).toBeNull();
  });

  it('decision_tree with a looping link does not hang', () => {
    const loop = { nodes: [{ id: 'a', text: p('A', 'أ'), yes: 'a', no: 'a' }, { id: 'b', text: p('B', 'ب') }, { id: 'c', text: p('C', 'ج') }], ...alt };
    render(<DecisionTree {...props('decision_tree', loop)} />);
    for (let i = 0; i < 5; i += 1) fireEvent.click(screen.getByTestId('tree-yes'));
    expect(screen.getByTestId('element-decision_tree')).toBeTruthy();
  });

  it('framework_builder starts in the wrong order', () => {
    render(<FrameworkBuilder {...props('framework_builder', { ...CASES[3][2], ...alt })} />);
    fireEvent.click(screen.getByTestId('piece-check'));
    expect(screen.getByTestId('piece-result').textContent).toBe('Not yet. Try another order.');
    expect(screen.getByTestId('piece-0').getAttribute('data-piece')).toBe('2');
  });

  it('framework_builder reaches the right order', () => {
    render(<FrameworkBuilder {...props('framework_builder', { ...CASES[3][2], ...alt })} />);
    // [2,1,0] -> up on pos 2 gives [2,0,1] -> up on pos 1 gives [0,2,1] -> up on pos 2 gives [0,1,2]
    fireEvent.click(screen.getByTestId('piece-up-2'));
    fireEvent.click(screen.getByTestId('piece-up-1'));
    fireEvent.click(screen.getByTestId('piece-up-2'));
    fireEvent.click(screen.getByTestId('piece-check'));
    expect(screen.getByTestId('piece-result').textContent).toBe('This order is right.');
  });

  it('self_explanation needs five words before it can be marked done', () => {
    render(<SelfExplanation {...props('self_explanation', { ...CASES[4][2], ...alt })} />);
    expect((screen.getByTestId('self-done') as HTMLButtonElement).disabled).toBe(true);
    fireEvent.change(screen.getByTestId('self-text'), { target: { value: 'one two three four five' } });
    expect(screen.getByTestId('self-words').textContent).toBe('5 words');
    fireEvent.click(screen.getByTestId('self-done'));
    expect(screen.getByTestId('self-result')).toBeTruthy();
  });

  it('confidence_slider names the level and locks', () => {
    render(<ConfidenceSlider {...props('confidence_slider', { ...CASES[5][2], ...alt })} />);
    expect(screen.getByTestId('confidence-level').textContent).toBe('Fairly sure');
    fireEvent.change(screen.getByLabelText('How sure?'), { target: { value: '4' } });
    expect(screen.getByTestId('confidence-level').textContent).toBe('Certain');
    fireEvent.click(screen.getByTestId('confidence-lock'));
    expect(screen.getByTestId('confidence-result').textContent).toBe('Your confidence: Certain');
    expect((screen.getByLabelText('How sure?') as HTMLInputElement).disabled).toBe(true);
  });

  it('code_trace_stepper steps through lines and keeps code left to right in Arabic', () => {
    render(<CodeTraceStepper {...props('code_trace_stepper', { ...CASES[6][2], ...alt }, 'ar')} />);
    expect(screen.getByTestId('code-line-0').getAttribute('aria-current')).toBe('step');
    expect(screen.getByTestId('code-line-0').parentElement?.getAttribute('dir')).toBe('ltr');
    fireEvent.click(screen.getByTestId('code-next'));
    expect(screen.getByTestId('code-line-1').getAttribute('aria-current')).toBe('step');
    expect(screen.getByTestId('code-note').textContent).toBe('أضف واحدا');
  });
});
