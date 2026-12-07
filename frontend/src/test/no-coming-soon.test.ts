import { describe, it, expect } from 'vitest';
import { readFileSync } from 'node:fs';
import { resolve } from 'node:path';

// P11-S2-T06: no "coming soon" text in the learner UI strings.
const EN = /coming (soon|next)|not ready yet|under construction/i;
const AR = /قريباً|قريبا|قادمة قريب/;

function strings(obj: unknown, path = '', out: [string, string][] = []): [string, string][] {
  if (typeof obj === 'string') out.push([path, obj]);
  else if (obj && typeof obj === 'object') {
    for (const [k, v] of Object.entries(obj)) strings(v, path ? `${path}.${k}` : k, out);
  }
  return out;
}

function load(name: string) {
  return JSON.parse(readFileSync(resolve(__dirname, '..', 'i18n', name), 'utf8'));
}

describe('no coming-soon text', () => {
  it('en.json has none', () => {
    const hits = strings(load('en.json')).filter(([, v]) => EN.test(v));
    expect(hits).toEqual([]);
  });
  it('ar.json has none', () => {
    const hits = strings(load('ar.json')).filter(([, v]) => AR.test(v));
    expect(hits).toEqual([]);
  });
});
