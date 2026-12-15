import axe from 'axe-core';
import type { Result, RunOptions } from 'axe-core';

/**
 * Own axe helper (J07a, chat-3 decision 2026-12-15: axe-core used directly, no vitest-axe).
 * axe-core is a devDependency, MPL-2.0, tests only, never imported by shipped code.
 *
 * shortcut: `color-contrast` is switched OFF. jsdom has no layout or computed paint, so axe cannot
 * judge contrast there and would report "incomplete" or wrong results. Contrast is checked by hand
 * with the token pairs (ADR-P11-004) until a browser runner exists. Upgrade: the Playwright axe
 * helper of WT-32 runs contrast in a real browser.
 */
export const JSDOM_AXE_OPTIONS: RunOptions = {
  runOnly: { type: 'tag', values: ['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa', 'wcag22aa'] },
  rules: { 'color-contrast': { enabled: false } },
};

/** Run axe on a rendered container and return the violations (empty list = clean). */
export async function axeViolations(container: Element, options: RunOptions = JSDOM_AXE_OPTIONS): Promise<Result[]> {
  const out = await axe.run(container, options);
  return out.violations;
}

/** One line per violation: rule id, impact, and the CSS selector of each failing node. */
export function formatViolations(violations: Result[]): string {
  return violations
    .map(v => `${v.id} (${v.impact ?? 'n/a'}): ${v.nodes.map(n => n.target.join(' ')).join(' | ')}`)
    .join('\n');
}

/** Throws with rule ids and node targets when the container has any violation. */
export async function expectNoAxeViolations(container: Element, options?: RunOptions): Promise<void> {
  const violations = await axeViolations(container, options);
  if (violations.length > 0) {
    throw new Error(`axe found ${violations.length} violation(s):\n${formatViolations(violations)}`);
  }
}
