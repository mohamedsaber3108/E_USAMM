import { describe, it, expect, vi } from 'vitest';
import { render, screen, fireEvent } from '@testing-library/react';
import { ToggleCompare } from './InteractiveBlocks';
import { describeG1aCommon } from './g1aCommon';
import { alt, p, props } from './g1aTestKit';

vi.mock('react-i18next', async () => (await import('./g1aTestKit')).i18nMock);

const data = { variants: [{ label: p('Without cache', 'بدون ذاكرة'), text: p('Slow path', 'مسار بطيء') }, { label: p('With cache', 'مع ذاكرة'), text: p('Fast path', 'مسار سريع') }] };

describeG1aCommon('toggle_compare', ToggleCompare, data);

describe('toggle_compare behaviour', () => {
  it('a click switches the text and the pressed state', () => {
    render(<ToggleCompare {...props('toggle_compare', { ...data, ...alt })} />);
    expect(screen.getByTestId('variant-text').textContent).toBe('Slow path');
    fireEvent.click(screen.getByTestId('variant-1'));
    expect(screen.getByTestId('variant-text').textContent).toBe('Fast path');
    expect(screen.getByTestId('variant-1').getAttribute('aria-pressed')).toBe('true');
    expect(screen.getByTestId('variant-0').getAttribute('aria-pressed')).toBe('false');
  });

  it.each([['en', 'ArrowRight', 'ArrowLeft'], ['ar', 'ArrowLeft', 'ArrowRight']] as const)('arrow keys move and focus follows (%s)', (lang, fwd, back) => {
    render(<ToggleCompare {...props('toggle_compare', { ...data, ...alt }, lang)} />);
    const first = screen.getByTestId('variant-0');
    first.focus();
    fireEvent.keyDown(first, { key: fwd });
    expect(document.activeElement).toBe(screen.getByTestId('variant-1'));
    fireEvent.keyDown(screen.getByTestId('variant-1'), { key: back });
    expect(document.activeElement).toBe(first);
    fireEvent.keyDown(first, { key: 'End' });
    expect(screen.getByTestId('variant-text').textContent).toBe(lang === 'ar' ? 'مسار سريع' : 'Fast path');
  });

  it('the text region is polite and the transition class is off in reduced motion', () => {
    const { unmount } = render(<ToggleCompare {...props('toggle_compare', { ...data, ...alt }, 'en', 0, true)} />);
    expect(screen.getByTestId('variant-text').getAttribute('aria-live')).toBe('polite');
    expect(screen.getByTestId('variant-text').className).not.toContain('transition');
    unmount();
    render(<ToggleCompare {...props('toggle_compare', { ...data, ...alt })} />);
    expect(screen.getByTestId('variant-text').className).toContain('transition');
  });
});
