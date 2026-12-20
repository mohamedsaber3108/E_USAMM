import { within } from '@testing-library/react';
import { axeViolations } from '@/test/axe';
import en from '@/i18n/en.json';
import ar from '@/i18n/ar.json';
import { loadModules } from '@/i18n/modules';

/**
 * WT-12 helpers: find controls without an accessible name, and give tests a `t` that reads the real
 * en/ar json plus the side files (so a missing key shows up as an empty or key-shaped name).
 */
const merged = loadModules(en as Record<string, unknown>, ar as Record<string, unknown>);

export type Lang = 'en' | 'ar';

function lookup(dict: Record<string, unknown>, key: string): string | undefined {
  const v = key.split('.').reduce<unknown>((o, k) => (o as Record<string, unknown> | undefined)?.[k], dict);
  return typeof v === 'string' ? v : undefined;
}

/** Same shape as i18next `t(key, defaultValue | options)` for the cases the public pages use. */
export function makeT(lang: Lang) {
  const dict = merged[lang];
  return (key: string, second?: unknown): string => {
    const found = lookup(dict, key);
    if (found !== undefined) return found;
    return typeof second === 'string' ? second : key;
  };
}

/** True when a string is the raw key (a missing translation). */
export function isMissing(lang: Lang, key: string): boolean {
  return lookup(merged[lang], key) === undefined;
}

const NAMED_ROLES = ['button', 'link', 'textbox', 'searchbox', 'combobox', 'checkbox', 'radio', 'switch', 'slider', 'tab'] as const;

/** One short line per control whose accessible name is empty. */
export function unnamedControls(container: HTMLElement): string[] {
  const q = within(container);
  const out: string[] = [];
  for (const role of NAMED_ROLES) {
    for (const el of q.queryAllByRole(role, { name: (n: string) => n.trim() === '' })) {
      out.push(`${role}: ${el.outerHTML.replace(/\s+/g, ' ').slice(0, 140)}`);
    }
  }
  return out;
}

const NAME_RULES = ['button-name', 'link-name', 'label', 'select-name', 'input-button-name', 'aria-command-name'];

/** axe name rules only (the helper from J07a, narrowed to naming). */
export async function axeNameViolations(container: HTMLElement): Promise<string[]> {
  const v = await axeViolations(container, {
    runOnly: { type: 'rule', values: NAME_RULES },
  });
  return v.flatMap((r) => r.nodes.map((n) => `${r.id}: ${n.target.join(' ')}`));
}
