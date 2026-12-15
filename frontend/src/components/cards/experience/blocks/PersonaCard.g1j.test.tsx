import { describe, it, expect, vi } from 'vitest';
import { render, screen } from '@testing-library/react';
import { PersonaCard } from './CalloutBlocks';
import { describeG1aCommon } from './g1aCommon';
import { alt, p, props } from './g1aTestKit';

vi.mock('react-i18next', async () => (await import('./g1aTestKit')).i18nMock);

const data = {
  persona: p('Salma, buyer', 'سلمى، مشترية'),
  goals: [p('Save time', 'توفير الوقت'), p('Pay easily', 'دفع سهل')],
  pains: [p('Slow checkout', 'دفع بطيء')],
};

describeG1aCommon('persona_card', PersonaCard, data);

describe('persona_card behaviour', () => {
  it('lists the name, the goals and the pains in English', () => {
    render(<PersonaCard {...props('persona_card', { ...data, ...alt })} />);
    expect(screen.getByText('Salma, buyer')).toBeTruthy();
    expect(screen.getByTestId('persona-goals').children.length).toBe(2);
    expect(screen.getByTestId('persona-pains').textContent).toBe('Slow checkout');
    expect(screen.getByRole('region', { name: 'Goals' })).toBeTruthy();
  });

  it('lists the same content in Arabic with Arabic headings', () => {
    render(<PersonaCard {...props('persona_card', { ...data, ...alt }, 'ar')} />);
    expect(screen.getByText('سلمى، مشترية')).toBeTruthy();
    expect(screen.getByTestId('persona-goals').textContent).toContain('توفير الوقت');
    expect(screen.getByRole('region', { name: 'نقاط الألم' })).toBeTruthy();
  });

  it('keyboard path: it has nothing to operate, so it adds no tab stop', () => {
    const { container } = render(<PersonaCard {...props('persona_card', { ...data, ...alt })} />);
    expect(container.querySelectorAll('button, a, input, [tabindex]').length).toBe(0);
  });

  it('shows the fallback when goals or pains are empty', () => {
    render(<PersonaCard {...props('persona_card', { ...data, pains: [], ...alt })} />);
    expect(screen.getByTestId('element-fallback').textContent).toBe('Fallback caption');
  });
});
