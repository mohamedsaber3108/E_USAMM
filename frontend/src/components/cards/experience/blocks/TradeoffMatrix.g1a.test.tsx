import { describe, it, expect, vi } from 'vitest';
import { render, screen, fireEvent } from '@testing-library/react';
import { TradeoffMatrix } from './DataElementBlocks';
import { describeG1aCommon } from './g1aCommon';
import { alt, p, props } from './g1aTestKit';

vi.mock('react-i18next', async () => (await import('./g1aTestKit')).i18nMock);

const data = {
  criteria: [{ label: p('Cost', 'التكلفة'), weight: 2 }, { label: p('Speed', 'السرعة'), weight: 1 }],
  options: [{ label: p('A', 'أ'), scores: [3, 1] }, { label: p('B', 'ب'), scores: [1, 5] }],
};

describeG1aCommon('tradeoff_matrix', TradeoffMatrix, data);

describe('tradeoff_matrix behaviour', () => {
  it('totals start from the given weights and change with a weight', () => {
    render(<TradeoffMatrix {...props('tradeoff_matrix', { ...data, ...alt })} />);
    expect(screen.getByTestId('total-0').textContent).toBe('7');
    expect(screen.getByTestId('total-1').textContent).toBe('7');
    const sliders = screen.getAllByRole('slider');
    fireEvent.change(sliders[1], { target: { value: '4' } });
    expect(screen.getByTestId('weight-1').textContent).toBe('4');
    expect(screen.getByTestId('total-0').textContent).toBe('10');
    expect(screen.getByTestId('total-1').textContent).toBe('22');
  });

  it('keyboard path: each weight is a native range input with a named label, in English and Arabic', () => {
    const { unmount } = render(<TradeoffMatrix {...props('tradeoff_matrix', { ...data, ...alt })} />);
    expect(screen.getByLabelText('Weight for Cost').tagName).toBe('INPUT');
    unmount();
    render(<TradeoffMatrix {...props('tradeoff_matrix', { ...data, ...alt }, 'ar')} />);
    const s = screen.getByLabelText('وزن التكلفة') as HTMLInputElement;
    s.focus();
    expect(document.activeElement).toBe(s);
    expect(s.min).toBe('0');
    expect(s.max).toBe('5');
  });

  it('shows the fallback when an option has the wrong number of scores', () => {
    const wrong = { ...data, options: [{ label: p('A', 'أ'), scores: [3] }, data.options[1]] };
    render(<TradeoffMatrix {...props('tradeoff_matrix', { ...wrong, ...alt })} />);
    expect(screen.getByTestId('element-fallback')).toBeTruthy();
  });
});
