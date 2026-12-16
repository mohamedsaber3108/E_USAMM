import { describe, it, expect, vi } from 'vitest';
import { render, screen, fireEvent } from '@testing-library/react';
import { ScaleStepper } from './SecondBatchBlocks';
import { describeG1aCommon } from './g1aCommon';
import { alt, p, props } from './g1aTestKit';

vi.mock('react-i18next', async () => (await import('./g1aTestKit')).i18nMock);

const data = {
  levels: [
    { label: p('1 user', 'مستخدم'), text: p('One box', 'خادم واحد') },
    { label: p('10k users', 'عشرة آلاف'), text: p('Cache added', 'أضيفت ذاكرة') },
    { label: p('1M users', 'مليون'), text: p('Many boxes', 'خوادم كثيرة') },
  ],
};

describeG1aCommon('scale_stepper', ScaleStepper, data);

describe('scale_stepper behaviour', () => {
  it('steps up and down, fills the bar, and disables the ends', () => {
    render(<ScaleStepper {...props('scale_stepper', { ...data, ...alt })} />);
    const down = screen.getByTestId('scale-down') as HTMLButtonElement;
    const up = screen.getByTestId('scale-up') as HTMLButtonElement;
    expect(down.disabled).toBe(true);
    fireEvent.click(up);
    expect(screen.getByTestId('scale-text').textContent).toContain('Cache added');
    expect(screen.getByTestId('scale-bar-1').getAttribute('data-on')).toBe('true');
    expect(screen.getByTestId('scale-bar-2').getAttribute('data-on')).toBe('false');
    fireEvent.click(up);
    expect(up.disabled).toBe(true);
    fireEvent.click(down);
    expect(screen.getByTestId('scale-text').textContent).toContain('Cache added');
  });

  it('keyboard path: both controls are native buttons that can take focus, with Arabic labels in Arabic', () => {
    render(<ScaleStepper {...props('scale_stepper', { ...data, ...alt }, 'ar')} />);
    const up = screen.getByTestId('scale-up') as HTMLButtonElement;
    expect(up.tagName).toBe('BUTTON');
    expect(up.textContent).toBe('أكبر');
    up.focus();
    expect(document.activeElement).toBe(up);
    expect(screen.getByTestId('scale-down').textContent).toBe('أصغر');
  });

  it('the level text is a polite live region and the bar has no transition in reduced motion', () => {
    render(<ScaleStepper {...props('scale_stepper', { ...data, ...alt }, 'en', 0, true)} />);
    expect(screen.getByTestId('scale-text').getAttribute('aria-live')).toBe('polite');
    expect(screen.getByTestId('scale-bar-0').className).not.toContain('transition');
  });
});
