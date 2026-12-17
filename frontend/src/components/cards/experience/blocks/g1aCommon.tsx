import { describe, it, expect } from 'vitest';
import { render, screen } from '@testing-library/react';
import { expectNoAxeViolations } from '@/test/axe';
import type { BlockProps } from '../types';
import { alt, props } from './g1aTestKit';

/** The checks every G1a block must pass: renders EN and AR, axe, fallback, alt text, reduced motion, no markup. */
export function describeG1aCommon(name: string, Comp: (b: BlockProps) => JSX.Element, data: Record<string, unknown>) {
  const full = { ...data, ...alt };
  describe(`${name} (common)`, () => {
    it.each(['en', 'ar'] as const)('renders %s with the right direction and no fallback', lang => {
      const { container } = render(<Comp {...props(name, full, lang)} />);
      expect(screen.getByTestId(`element-${name}`).getAttribute('dir')).toBe(lang === 'ar' ? 'rtl' : 'ltr');
      expect(screen.getByTestId(`element-${name}`).textContent).toContain(lang === 'ar' ? 'خطوة b0' : 'Beat b0');
      expect(container.querySelector('[data-testid="element-fallback"]')).toBeNull();
    });

    it.each(['en', 'ar'] as const)('has no axe violations in %s', async lang => {
      const { container } = render(<Comp {...props(name, full, lang)} />);
      await expectNoAxeViolations(container);
    });

    it.each([undefined, {}, { junk: 1 }])('shows the fallback caption when the data is missing or wrong (%j)', bad => {
      render(<Comp {...props(name, bad === undefined ? undefined : { ...bad, ...alt })} />);
      // With no data at all there is no caption to show, but the fallback frame still replaces the figure.
      expect(screen.getByTestId('element-fallback').textContent).toBe(bad === undefined ? '' : 'Fallback caption');
      expect(screen.queryByRole('figure')).toBeNull();
    });

    it('falls back to the alt text when there is no fallback caption, in Arabic too', () => {
      render(<Comp {...props(name, { alt: alt.alt }, 'ar')} />);
      expect(screen.getByTestId('element-fallback').textContent).toBe('نص بديل');
    });

    it('exposes alt text and marks reduced motion', () => {
      render(<Comp {...props(name, full, 'en', 0, true)} />);
      expect(screen.getByTestId(`element-${name}`).getAttribute('data-reduced-motion')).toBe('true');
      expect(screen.getByRole('figure').getAttribute('aria-label')).toBe('Alt text');
    });

    it('never turns text into markup', () => {
      const text = JSON.stringify(data).replace(/"(en|ar)":"([^"]*)"/g, '"$1":"<b>$2</b>"');
      const { container } = render(<Comp {...props(name, { ...JSON.parse(text), ...alt })} />);
      expect(container.querySelector('b')).toBeNull();
    });
  });
}
