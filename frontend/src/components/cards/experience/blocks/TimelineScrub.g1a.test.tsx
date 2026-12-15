import { describe, it, expect, vi } from 'vitest';
import { render, screen, fireEvent } from '@testing-library/react';
import { TimelineScrub } from './InteractiveBlocks';
import { describeG1aCommon } from './g1aCommon';
import { alt, p, props } from './g1aTestKit';

vi.mock('react-i18next', async () => (await import('./g1aTestKit')).i18nMock);

const data = {
  events: [
    { when: '1990', title: p('Start', 'البداية') },
    { when: '2000', title: p('Growth', 'النمو') },
    { when: '2010', title: p('Peak', 'الذروة') },
  ],
};

describeG1aCommon('timeline_scrub', TimelineScrub, data);

describe('timeline_scrub behaviour', () => {
  it('the range input moves through the events', () => {
    render(<TimelineScrub {...props('timeline_scrub', { ...data, ...alt })} />);
    expect(screen.getByTestId('timeline-current').textContent).toBe('1990Start');
    const range = screen.getByRole('slider') as HTMLInputElement;
    expect(range.max).toBe('2');
    fireEvent.change(range, { target: { value: '2' } });
    expect(screen.getByTestId('timeline-current').textContent).toBe('2010Peak');
  });

  it('keyboard path: a native range input with a name, focusable, in Arabic too', () => {
    render(<TimelineScrub {...props('timeline_scrub', { ...data, ...alt }, 'ar')} />);
    const range = screen.getByLabelText('موضع الخط الزمني') as HTMLInputElement;
    range.focus();
    expect(document.activeElement).toBe(range);
    fireEvent.change(range, { target: { value: '1' } });
    expect(screen.getByTestId('timeline-current').textContent).toBe('2000النمو');
    expect(screen.getByTestId('timeline-current').getAttribute('aria-live')).toBe('polite');
  });

  it('one event still renders with a range that cannot move', () => {
    render(<TimelineScrub {...props('timeline_scrub', { events: [data.events[0]], ...alt })} />);
    expect((screen.getByRole('slider') as HTMLInputElement).max).toBe('0');
  });

  it('has no motion of its own, so reduced motion needs no extra switch', () => {
    const { container } = render(<TimelineScrub {...props('timeline_scrub', { ...data, ...alt }, 'en', 0, true)} />);
    expect(container.innerHTML).not.toContain('transition');
  });
});
