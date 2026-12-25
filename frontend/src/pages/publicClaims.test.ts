/**
 * E0-2 guard: public pages never show hard-coded counts, ratings or
 * "16 free courses" again. Real numbers come from /public/counters/.
 */
import { describe, it, expect } from 'vitest';
import { readFileSync } from 'node:fs';
import { resolve } from 'node:path';
import en from '@/i18n/en.json';
import ar from '@/i18n/ar.json';

const BANNED = [/\b55\+/, /\b500\+/, /\b620\+/, /4\.8\s*\/\s*5/, /\b16 (free|دورة)/i, /hundreds of learners/i, /مئات المتعلمين/];
const PAGES = ['Landing.tsx', 'About.tsx', 'FAQ.tsx'];

function strings(o: unknown): string[] {
  if (typeof o === 'string') return [o];
  if (o && typeof o === 'object') return Object.values(o).flatMap(strings);
  return [];
}

describe('public pages tell the truth', () => {
  it.each(PAGES)('%s has no hard-coded claim', (file) => {
    const src = readFileSync(resolve(__dirname, file), 'utf-8');
    for (const re of BANNED) expect(src).not.toMatch(re);
  });

  it.each([['en', en], ['ar', ar]] as const)('%s landing, about and faq text has no hard-coded claim', (_l, dict) => {
    const d = dict as Record<string, unknown>;
    const text = strings([d.landing, d.about, d.faq]).join('\n');
    for (const re of BANNED) expect(text).not.toMatch(re);
  });
});
