import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen, fireEvent } from '@testing-library/react';
import en from '@/i18n/en.json';
import ar from '@/i18n/ar.json';
import { getCardRenderer } from '../registry';
import DefaultCard from '../DefaultCard';
import McqCard from '../McqCard';
import type { CardRendererProps } from '../types';

const env = vi.hoisted(() => ({ lang: 'en', reduced: false }));

vi.mock('react-i18next', () => ({
  useTranslation: () => ({
    t: (key: string, vars?: Record<string, unknown>) => {
      const dict = env.lang === 'ar' ? ar : en;
      const v = key.split('.').reduce<unknown>((o, k) => (o as Record<string, unknown>)?.[k], dict);
      if (typeof v !== 'string') return key;
      return v.replace(/\{\{(\w+)\}\}/g, (_, k: string) => String(vars?.[k] ?? ''));
    },
    i18n: { language: env.lang },
  }),
}));
const api = vi.hoisted(() => ({ journeyApi: { completeBeat: vi.fn() } }));
vi.mock('@/api', () => api);
vi.mock('framer-motion', async importOriginal => ({
  ...(await importOriginal<typeof import('framer-motion')>()),
  useReducedMotion: () => env.reduced,
}));

beforeEach(() => {
  env.lang = 'en';
  env.reduced = false;
  api.journeyApi.completeBeat.mockReset();
  api.journeyApi.completeBeat.mockResolvedValue({ data: {} });
});

const el = (id: string, x: number, en: string, ar: string) => ({ id, kind: 'box', x, y: 0, style: 'primary', label: { en, ar } });
const beat = (id: string, en: string, arText: string, extra = {}) => ({
  id, block: 'explainer_canvas', text: { en, ar: arText }, ops: [{ op: 'highlight', target: 'e0' }], reveal: 'auto', ...extra,
});
const experience = {
  version: 1,
  spec: {
    elements: [el('e0', 0, 'Cache', 'الذاكرة'), el('e1', 3, 'Server', 'الخادم')],
    beats: [beat('b0', 'First beat', 'الخطوة الأولى'), beat('b1', 'Second beat', 'الخطوة الثانية'), beat('b2', 'Third beat', 'الخطوة الثالثة')],
  },
};
const detail = {
  id: 1, card_id: 'k1', title: 'K', title_ar: '', type: 'knowledge' as const, variant: '', phase: null,
  content: 'Plain card body', content_ar: '', details: {}, details_ar: {},
};

const props = (d: unknown): CardRendererProps => ({
  slug: 's', title: 'K', cardType: 'knowledge', detail: d as CardRendererProps['detail'],
  choice: null, onChoice: () => {}, text: '', onText: () => {}, disabled: false, result: null,
});

function show(d: unknown = { ...detail, experience }, type = 'knowledge', variant = '') {
  const Renderer = getCardRenderer(type, variant, !!(d as { experience?: unknown }).experience);
  return render(<Renderer {...props(d)} cardType={type as CardRendererProps['cardType']} />);
}

describe('registry with experience', () => {
  it('without experience returns the same renderers as before', () => {
    expect(getCardRenderer('knowledge', '')).toBe(DefaultCard);
    expect(getCardRenderer('quiz', 'mcq')).toBe(McqCard);
    expect(getCardRenderer('knowledge', '', false)).toBe(DefaultCard);
  });

  it('keeps one component identity per base renderer', () => {
    expect(getCardRenderer('knowledge', '', true)).toBe(getCardRenderer('knowledge', '', true));
    expect(getCardRenderer('knowledge', '', true)).not.toBe(DefaultCard);
  });
});

describe('ExperienceCard', () => {
  it('shows the first beat, and Back is off at beat 0', async () => {
    show();
    expect(await screen.findByText('First beat')).toBeTruthy();
    expect(screen.getByTestId('beat-status').textContent).toBe('Step 1 of 3');
    expect((screen.getByRole('button', { name: 'Back' }) as HTMLButtonElement).disabled).toBe(true);
    expect(screen.queryByText('Plain card body')).toBeNull();
  });

  it('Next advances, the last beat offers Replay, Replay goes to beat 1', async () => {
    show();
    await screen.findByText('First beat');
    fireEvent.click(screen.getByRole('button', { name: 'Next' }));
    expect(await screen.findByText('Second beat')).toBeTruthy();
    fireEvent.click(screen.getByRole('button', { name: 'Next' }));
    expect(await screen.findByText('Third beat')).toBeTruthy();
    expect(screen.queryByRole('button', { name: 'Next' })).toBeNull();
    fireEvent.click(screen.getByRole('button', { name: 'Replay' }));
    expect(await screen.findByText('First beat')).toBeTruthy();
  });

  it('dots mark the current beat and block jumping ahead', async () => {
    show();
    await screen.findByText('First beat');
    expect(screen.getByRole('button', { name: 'Go to step 1' }).getAttribute('aria-current')).toBe('step');
    expect((screen.getByRole('button', { name: 'Go to step 3' }) as HTMLButtonElement).disabled).toBe(true);
    fireEvent.click(screen.getByRole('button', { name: 'Go to step 2' }));
    expect(await screen.findByText('Second beat')).toBeTruthy();
  });

  it('arrow keys move in English and swap in Arabic; Space goes next', async () => {
    show();
    const region = screen.getByTestId('experience-card');
    await screen.findByText('First beat');
    fireEvent.keyDown(region, { key: 'ArrowRight' });
    expect(await screen.findByText('Second beat')).toBeTruthy();
    fireEvent.keyDown(region, { key: 'ArrowLeft' });
    expect(await screen.findByText('First beat')).toBeTruthy();
    fireEvent.keyDown(region, { key: ' ' });
    expect(await screen.findByText('Second beat')).toBeTruthy();
  });

  it('in Arabic the section is rtl, Left is forward, and Right is back', async () => {
    env.lang = 'ar';
    show();
    const region = screen.getByTestId('experience-card');
    expect(region.getAttribute('dir')).toBe('rtl');
    expect(await screen.findByText('الخطوة الأولى')).toBeTruthy();
    fireEvent.keyDown(region, { key: 'ArrowRight' });
    expect(screen.getByTestId('beat-status').textContent).toBe('الخطوة 1 من 3');
    fireEvent.keyDown(region, { key: 'ArrowLeft' });
    expect(await screen.findByText('الخطوة الثانية')).toBeTruthy();
  });

  it('the language toggle keeps the beat index', async () => {
    show();
    await screen.findByText('First beat');
    fireEvent.click(screen.getByRole('button', { name: 'Next' }));
    await screen.findByText('Second beat');
    fireEvent.click(screen.getByRole('button', { name: 'العربية' }));
    expect(await screen.findByText('الخطوة الثانية')).toBeTruthy();
    expect(screen.getByTestId('experience-card').getAttribute('dir')).toBe('rtl');
    fireEvent.click(screen.getByRole('button', { name: 'English' }));
    expect(await screen.findByText('Second beat')).toBeTruthy();
  });

  it('keys typed on a button are left to the button', async () => {
    show();
    await screen.findByText('First beat');
    fireEvent.keyDown(screen.getByRole('button', { name: 'Next' }), { key: 'ArrowRight' });
    expect(screen.getByTestId('beat-status').textContent).toBe('Step 1 of 3');
  });

  it('passes the reduced-motion flag to the block and drops the entrance animation', async () => {
    env.reduced = true;
    show();
    const block = await screen.findByTestId('scene-block');
    expect(block.getAttribute('data-reduced-motion')).toBe('true');
    expect(screen.getByTestId('beat-stage').className).not.toContain('animate-in');
  });

  it('a quiz card keeps its own answer controls under the scene', async () => {
    const quiz = { ...detail, type: 'quiz' as const, variant: 'mcq', details: { options: ['Yes', 'No'] }, experience };
    show(quiz, 'quiz', 'mcq');
    await screen.findByText('First beat');
    expect(screen.getAllByRole('radio').length).toBe(2);
  });

  it('a broken scene falls back to the plain card', () => {
    show({ ...detail, experience: { version: 1, spec: { elements: [], beats: [] } } });
    expect(screen.getByText('Plain card body')).toBeTruthy();
  });

  it('tells the server about each beat once, and not again on Back', async () => {
    show();
    await screen.findByText('First beat');
    fireEvent.click(screen.getByRole('button', { name: 'Next' }));
    await screen.findByText('Second beat');
    fireEvent.click(screen.getByRole('button', { name: 'Back' }));
    await screen.findByText('First beat');
    fireEvent.click(screen.getByRole('button', { name: 'Next' }));
    await screen.findByText('Second beat');
    expect(api.journeyApi.completeBeat.mock.calls).toEqual([['s', 1, 0], ['s', 1, 1]]);
  });

  it('shows a retry when saving fails, and sends the beat again on retry', async () => {
    api.journeyApi.completeBeat.mockRejectedValueOnce(new Error('network'));
    show();
    const alert = await screen.findByRole('alert');
    expect(alert.textContent).toContain(en.learn.experience.saveFailed);
    fireEvent.click(screen.getByRole('button', { name: en.learn.retry }));
    await vi.waitFor(() => expect(api.journeyApi.completeBeat).toHaveBeenCalledTimes(2));
    await vi.waitFor(() => expect(screen.queryByRole('alert')).toBeNull());
  });

  it('card A then card B posts the beats of B', async () => {
    const two = {
      ...detail, id: 2, card_id: 'k2',
      experience: { version: 1, spec: { elements: experience.spec.elements, beats: [beat('c0', 'B first', 'ب'), beat('c1', 'B second', 'ج')] } },
    };
    const Renderer = getCardRenderer('knowledge', '', true);
    const { rerender } = render(<Renderer {...props({ ...detail, experience })} />);
    await screen.findByText('First beat');
    fireEvent.click(screen.getByRole('button', { name: 'Next' }));
    await screen.findByText('Second beat');
    rerender(<Renderer {...props(two)} />);
    await screen.findByText('B first');
    fireEvent.click(screen.getByRole('button', { name: 'Next' }));
    await screen.findByText('B second');
    expect(api.journeyApi.completeBeat.mock.calls).toEqual([['s', 1, 0], ['s', 1, 1], ['s', 2, 0], ['s', 2, 1]]);
  });

  it('a 3-beat card then a 1-beat card: no crash, beat state starts at 0', async () => {
    const one = {
      ...detail, id: 2, card_id: 'k2',
      experience: { version: 1, spec: { elements: experience.spec.elements, beats: [beat('c0', 'Only beat', 'الخطوة الوحيدة')] } },
    };
    const Renderer = getCardRenderer('knowledge', '', true);
    const { rerender } = render(<Renderer {...props({ ...detail, experience })} />);
    await screen.findByText('First beat');
    fireEvent.click(screen.getByRole('button', { name: 'Next' }));
    fireEvent.click(screen.getByRole('button', { name: 'Next' }));
    await screen.findByText('Third beat');
    rerender(<Renderer {...props(one)} />);
    expect(await screen.findByText('Only beat')).toBeTruthy();
    expect(screen.getByTestId('beat-status').textContent).toBe('Step 1 of 1');
  });

  it('shows the element labels the beat touches', async () => {
    show();
    expect(await screen.findByText('Cache')).toBeTruthy();
  });
});
