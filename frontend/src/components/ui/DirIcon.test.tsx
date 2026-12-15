import { describe, it, expect, afterEach } from 'vitest';
import { render } from '@testing-library/react';
import i18n from '@/i18n';
import { DirIcon } from './DirIcon';
import { Bdi } from './Bdi';

afterEach(async () => {
  await i18n.changeLanguage('en');
});

describe('DirIcon', () => {
  it('does not flip in English', async () => {
    await i18n.changeLanguage('en');
    const { container } = render(<DirIcon><svg className="h-4" data-testid="i" /></DirIcon>);
    const svg = container.querySelector('svg')!;
    expect(svg.getAttribute('class')).toBe('h-4');
    expect(svg.getAttribute('aria-hidden')).toBe('true');
  });

  it('flips in Arabic', async () => {
    await i18n.changeLanguage('ar');
    const { container } = render(<DirIcon><svg className="h-4" /></DirIcon>);
    expect(container.querySelector('svg')!.getAttribute('class')).toBe('h-4 -scale-x-100');
  });

  it('does not flip when flip is false', async () => {
    await i18n.changeLanguage('ar');
    const { container } = render(<DirIcon flip={false}><svg className="h-4" /></DirIcon>);
    expect(container.querySelector('svg')!.getAttribute('class')).toBe('h-4');
  });
});

describe('Bdi', () => {
  it('renders a bdi element around the text', () => {
    const { container } = render(<Bdi>user@example.com</Bdi>);
    expect(container.querySelector('bdi')!.textContent).toBe('user@example.com');
  });
});
