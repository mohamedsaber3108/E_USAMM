import en from '@/i18n/en.json';
import ar from '@/i18n/ar.json';
import type { BlockProps, SceneSpec } from '../types';

/** Shared setup of the G1a block tests (test only, never imported by shipped code). */
export const env = { lang: 'en' };

export const i18nMock = {
  useTranslation: () => ({
    t: (key: string, opts?: Record<string, string>) => {
      const dict = env.lang === 'ar' ? ar : en;
      const v = key.split('.').reduce<unknown>((o, k) => (o as Record<string, unknown>)?.[k], dict);
      return typeof v === 'string' ? v.replace(/\{\{(\w+)\}\}/g, (_m, k) => opts?.[k] ?? '') : key;
    },
  }),
};

export const p = (e: string, a: string) => ({ en: e, ar: a });
export const alt = { alt: p('Alt text', 'نص بديل'), fallback: p('Fallback caption', 'وصف بديل') };

export function props(block: string, data: Record<string, unknown> | undefined, lang: 'en' | 'ar' = 'en', beatIndex = 0, reducedMotion = false): BlockProps {
  const beat = (id: string) => ({ id, block, text: p(`Beat ${id}`, `خطوة ${id}`), ops: [], reveal: 'auto' as const, data });
  const spec: SceneSpec = { elements: [], beats: [beat('b0'), beat('b1'), beat('b2')] };
  env.lang = lang;
  return { spec, beatIndex, lang, reducedMotion };
}
