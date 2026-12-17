import { describe, it, expect, vi } from 'vitest';
import { render, screen } from '@testing-library/react';
import { MetricPanel } from './DataElementBlocks';
import { describeG1aCommon } from './g1aCommon';
import { alt, p, props } from './g1aTestKit';

vi.mock('react-i18next', async () => (await import('./g1aTestKit')).i18nMock);

const data = { metrics: [{ label: p('Latency', 'التأخير'), values: ['200', '80'], unit: 'ms' }, { label: p('Cost', 'التكلفة'), values: ['9'] }] };

describeG1aCommon('metric_panel', MetricPanel, data);

describe('metric_panel behaviour', () => {
  it('value follows the beat, keeps the last value, and shows the unit', () => {
    const { unmount } = render(<MetricPanel {...props('metric_panel', { ...data, ...alt }, 'en', 0)} />);
    expect(screen.getByTestId('metric-0').textContent).toBe('200ms');
    unmount();
    render(<MetricPanel {...props('metric_panel', { ...data, ...alt }, 'ar', 2)} />);
    expect(screen.getByTestId('metric-0').textContent).toBe('80ms');
    expect(screen.getByTestId('metric-1').textContent).toBe('9');
  });

  it('is a description list, so a screen reader pairs each label with its value', () => {
    const { container } = render(<MetricPanel {...props('metric_panel', { ...data, ...alt })} />);
    expect(container.querySelectorAll('dt').length).toBe(2);
    expect(container.querySelectorAll('dd').length).toBe(2);
  });

  it('has no interactive control, so the keyboard path is plain reading order', () => {
    const { container } = render(<MetricPanel {...props('metric_panel', { ...data, ...alt })} />);
    expect(container.querySelector('button, input, [tabindex]')).toBeNull();
  });
});
