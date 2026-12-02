import { describe, it, expect, vi } from 'vitest';
import { render, screen } from '@testing-library/react';
import en from '@/i18n/en.json';
import ar from '@/i18n/ar.json';
import PracticeStandardPanel from './PracticeStandardPanel';

vi.mock('react-i18next', () => ({
  useTranslation: () => ({ t: (k: string, o?: Record<string, unknown>) => (o ? `${k}|${JSON.stringify(o)}` : k) }),
}));

describe('PracticeStandardPanel (O19-4a part 2)', () => {
  it('shows goal, skill, done-when, pass score and prerequisites with their state', () => {
    render(
      <PracticeStandardPanel
        objective="Write a for loop"
        skill="loops"
        completion_criteria="Prints 1 to 10"
        pass_score={75}
        prerequisites={[{ id: 1, title: 'Basics', passed: true }, { id: 2, title: 'Variables', passed: false }]}
      />,
    );
    const panel = screen.getByTestId('practice-standard');
    for (const text of ['Write a for loop', 'loops', 'Prints 1 to 10', 'Basics', 'Variables']) expect(panel.textContent).toContain(text);
    expect(panel.textContent).toContain('practice.standard.passScore|{"score":75}');
    expect(panel.textContent).toContain('practice.standard.passed');
    expect(panel.textContent).toContain('practice.standard.notYet');
    expect(panel.textContent).toContain('practice.standard.advisory');
  });

  it('renders nothing for a problem without the standard fields (older server)', () => {
    const { container } = render(<PracticeStandardPanel />);
    expect(container.innerHTML).toBe('');
  });

  it('renders author text as text', () => {
    render(<PracticeStandardPanel objective={'<b onclick="x()">bold</b>'} />);
    const panel = screen.getByTestId('practice-standard');
    expect(panel.querySelector('b')).toBeNull();
    expect(panel.textContent).toContain('<b onclick="x()">bold</b>');
  });

  it('has the same keys in English and Arabic', () => {
    const e = Object.keys((en as { practice: { standard: object } }).practice.standard).sort();
    const a = Object.keys((ar as { practice: { standard: object } }).practice.standard).sort();
    expect(a).toEqual(e);
    expect(e).toEqual(['advisory', 'before', 'done', 'notYet', 'objective', 'passScore', 'passed', 'skill']);
  });
});
