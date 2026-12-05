import { describe, it, expect, vi } from 'vitest';
import { render, screen, fireEvent } from '@testing-library/react';
import en from '@/i18n/en.json';
import ar from '@/i18n/ar.json';
import { LockedCard, GuidedNextBar, ModeChangeNotice } from './CoursePlayer';
import type { CardType } from '@/api';

vi.mock('react-i18next', () => ({
  initReactI18next: { type: '3rdParty', init: () => {} },
  useTranslation: () => ({
    t: (key: string, opts?: Record<string, unknown>) => {
      const v = key.split('.').reduce<unknown>((o, k) => (o as Record<string, unknown>)?.[k], en);
      return typeof v === 'string' ? v.replace('{{title}}', String(opts?.title ?? '')) : key;
    },
    i18n: { language: 'en' },
  }),
}));

const card = (id: number, title: string, extra: Partial<CardType> = {}): CardType => ({
  id, card_id: `k${id}`, card_type: 'knowledge', title, content: '', details: {}, points: 5, order: id,
  is_preview: false, ...extra,
});

describe('guided mode parts (O19-3.2b)', () => {
  it('a locked card is a disabled button that keyboard users can reach and that explains itself', () => {
    const onClick = vi.fn();
    render(<LockedCard card={card(2, 'Loops')} onClick={onClick} />);
    const el = screen.getByRole('button', { name: 'Locked card: Loops. Finish the earlier cards first.' });
    expect(el.getAttribute('aria-disabled')).toBe('true');
    el.focus();
    expect(document.activeElement).toBe(el);
    fireEvent.click(el);
    expect(onClick).toHaveBeenCalledTimes(1); // the page shows the "finish earlier cards" toast
  });

  it('the next bar is given the full card list (the grid filter does not reach it) and opens the next card', () => {
    const onOpen = vi.fn();
    const all = [card(1, 'Intro', { is_completed: true }), card(2, 'Quiz one', { card_type: 'quiz' })];
    render(<GuidedNextBar cards={all} nextCardId={2} onOpen={onOpen} />);
    fireEvent.click(screen.getByRole('button', { name: en.player.guided.open }));
    expect(onOpen).toHaveBeenCalledWith(all[1]);
  });

  it('the next bar names the next card and opens it', () => {
    const onOpen = vi.fn();
    const cards = [card(1, 'Intro', { is_completed: true }), card(2, 'Loops')];
    render(<GuidedNextBar cards={cards} nextCardId={2} onOpen={onOpen} />);
    expect(screen.getByText('Loops')).toBeTruthy();
    fireEvent.click(screen.getByRole('button', { name: en.player.guided.open }));
    expect(onOpen).toHaveBeenCalledWith(cards[1]);
  });

  it('the Open next card button is at least 44px high on small screens', () => {
    render(<GuidedNextBar cards={[card(1, 'Intro'), card(2, 'Loops')]} nextCardId={2} onOpen={() => {}} />);
    expect(screen.getByRole('button', { name: en.player.guided.open }).className).toContain('min-h-11');
  });

  it('says all done when there is no next card', () => {
    render(<GuidedNextBar cards={[card(1, 'Intro', { is_completed: true })]} nextCardId={null} onOpen={() => {}} />);
    expect(screen.getByText(en.player.guided.allDone)).toBeTruthy();
  });

  it('has the same guided strings in Arabic', () => {
    expect(Object.keys(ar.player.guided).sort()).toEqual(Object.keys(en.player.guided).sort());
  });
});

describe('ModeChangeNotice (O19-3.2b follow-up)', () => {
  it('keeps an empty live region when there is no notice', () => {
    render(<ModeChangeNotice notice={null} onDismiss={() => {}} />);
    const region = screen.getByRole('status');
    expect(region.textContent).toBe('');
    expect(screen.queryByRole('button')).toBeNull();
  });

  it('shows the text in the live region and Dismiss outside it', () => {
    const onDismiss = vi.fn();
    render(<ModeChangeNotice notice="nowGuided" onDismiss={onDismiss} />);
    const region = screen.getByRole('status');
    expect(region.textContent).toContain('opens cards in order');
    const button = screen.getByRole('button', { name: 'Dismiss' });
    expect(region.contains(button)).toBe(false);
    fireEvent.click(button);
    expect(onDismiss).toHaveBeenCalledTimes(1);
  });
});
