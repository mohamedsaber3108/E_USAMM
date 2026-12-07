import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import en from '@/i18n/en.json';
import ItemView from './ItemView';
import type { DrillInstance } from '@/api';

const api = vi.hoisted(() => ({ attempt: vi.fn(), hint: vi.fn(), reveal: vi.fn() }));

vi.mock('react-i18next', () => ({
  useTranslation: () => ({
    t: (key: string) => {
      const v = key.split('.').reduce<unknown>((o, k) => (o as Record<string, unknown>)?.[k], en);
      return typeof v === 'string' ? v : key;
    },
    i18n: { language: 'en' },
  }),
}));
vi.mock('@/api', () => ({ drillApi: api }));

const base = { id: 5, template: 't', title: 'T', stem: 'Look.', attempt_no: 1, hints_total: 0 };
const ok = {
  data: { correct: true, score: 100, feedback_key: 'correct', message: 'Correct.', hints_used: 0, revealed: false, xp_awarded: 10 },
};

beforeEach(() => Object.values(api).forEach((f) => f.mockReset()));

describe('visual drill families', () => {
  it('chart_read draws the chart and submits the typed number', async () => {
    api.attempt.mockResolvedValue(ok);
    const inst: DrillInstance = {
      ...base, family: 'chart_read',
      inputs: {
        type: 'number', has_unit: false,
        chart: { kind: 'bar', labels: ['Mon', 'Tue'], series: [{ name: 'Sales', values: [20, 45] }] },
      },
    };
    render(<ItemView instance={inst} onNext={() => {}} />);
    expect(screen.getByTestId('drill-chart')).toBeTruthy();
    expect(screen.getByRole('img', { name: 'Chart' })).toBeTruthy();
    fireEvent.change(screen.getByRole('textbox'), { target: { value: '45' } });
    fireEvent.click(screen.getByRole('button', { name: 'Submit' }));
    await waitFor(() => expect(api.attempt).toHaveBeenCalled());
    expect(api.attempt.mock.calls[0][1].submission).toEqual({ value: '45' });
  });

  it('diagnosis_logs shows the log left to right with the choices', async () => {
    api.attempt.mockResolvedValue(ok);
    const inst: DrillInstance = {
      ...base, family: 'diagnosis_logs',
      inputs: {
        type: 'single_choice', log: '12:00 db: pool 97/100',
        options: [{ id: '0', text: 'Pool is full' }, { id: '1', text: 'Disk full' }],
      },
    };
    render(<ItemView instance={inst} onNext={() => {}} />);
    const log = screen.getByTestId('drill-log');
    expect(log.getAttribute('dir')).toBe('ltr');
    expect(log.textContent).toContain('pool 97/100');
    fireEvent.click(screen.getByLabelText('Pool is full'));
    fireEvent.click(screen.getByRole('button', { name: 'Submit' }));
    await waitFor(() => expect(api.attempt).toHaveBeenCalled());
    expect(api.attempt.mock.calls[0][1].submission).toEqual({ choice: '0' });
  });

  it('design_critique toggles boxes with the keyboard buttons and submits the picks', async () => {
    api.attempt.mockResolvedValue(ok);
    const inst: DrillInstance = {
      ...base, family: 'design_critique',
      inputs: {
        type: 'hotspots',
        regions: [
          { id: 'a', label: 'Top', x: 0, y: 0, w: 100, h: 20 },
          { id: 'b', label: 'Button', x: 10, y: 30, w: 30, h: 10 },
        ],
      },
    };
    render(<ItemView instance={inst} onNext={() => {}} />);
    expect((screen.getByRole('button', { name: 'Submit' }) as HTMLButtonElement).disabled).toBe(true);
    const box = screen.getByRole('button', { name: 'Button' });
    expect(box.getAttribute('aria-pressed')).toBe('false');
    fireEvent.click(box);
    expect(box.getAttribute('aria-pressed')).toBe('true');
    fireEvent.click(screen.getByRole('button', { name: 'Submit' }));
    await waitFor(() => expect(api.attempt).toHaveBeenCalled());
    expect(api.attempt.mock.calls[0][1].submission).toEqual({ selected: ['b'] });
  });
});
