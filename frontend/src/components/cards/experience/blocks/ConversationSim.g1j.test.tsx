import { describe, it, expect, vi } from 'vitest';
import { render, screen, fireEvent } from '@testing-library/react';
import { ConversationSim } from './InteractiveBlocks';
import { describeG1aCommon } from './g1aCommon';
import { alt, p, props } from './g1aTestKit';

vi.mock('react-i18next', async () => (await import('./g1aTestKit')).i18nMock);

const data = {
  turns: [
    { who: 'them', text: p('Your order is late', 'طلبك متأخر') },
    { who: 'you', text: p('Sorry, checking now', 'آسف، أتحقق الآن') },
    { who: 'them', text: p('Thank you', 'شكرا') },
  ],
};

describeG1aCommon('conversation_sim', ConversationSim, data);

describe('conversation_sim behaviour', () => {
  it('reveals one message at a time and removes the button at the end', () => {
    render(<ConversationSim {...props('conversation_sim', { ...data, ...alt })} />);
    expect(screen.queryByTestId('turn-1')).toBeNull();
    expect(screen.getByTestId('turn-0').getAttribute('data-who')).toBe('them');
    fireEvent.click(screen.getByTestId('next-turn'));
    expect(screen.getByTestId('turn-1').getAttribute('data-who')).toBe('you');
    fireEvent.click(screen.getByTestId('next-turn'));
    expect(screen.getByTestId('turn-2').textContent).toContain('Thank you');
    expect(screen.queryByTestId('next-turn')).toBeNull();
  });

  it('keyboard path: the next button is native and takes focus, with Arabic text in Arabic', () => {
    render(<ConversationSim {...props('conversation_sim', { ...data, ...alt }, 'ar')} />);
    const next = screen.getByTestId('next-turn');
    expect(next.tagName).toBe('BUTTON');
    expect(next.textContent).toBe('الرسالة التالية');
    next.focus();
    expect(document.activeElement).toBe(next);
    expect(screen.getByTestId('turn-0').textContent).toContain('طلبك متأخر');
    expect(screen.getByRole('list').getAttribute('aria-label')).toBe('المحادثة');
  });

  it('has no motion of its own in reduced motion', () => {
    const { container } = render(<ConversationSim {...props('conversation_sim', { ...data, ...alt }, 'en', 0, true)} />);
    expect(container.innerHTML).not.toContain('transition');
  });

  it('a single turn shows no next button', () => {
    render(<ConversationSim {...props('conversation_sim', { turns: [data.turns[0]], ...alt })} />);
    expect(screen.queryByTestId('next-turn')).toBeNull();
  });
});
