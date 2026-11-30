import { describe, it, expect, vi } from 'vitest';
import { render, screen, fireEvent } from '@testing-library/react';
import en from '@/i18n/en.json';
import ar from '@/i18n/ar.json';
import { LockedCard, GuidedNextBar } from './CoursePlayer';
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
  it('a locked card names itself for screen readers and is not a button', () => {
    render(<LockedCard card={card(2, 'Loops')} />);
    const el = screen.getByRole('img', { name: 'Locked card: Loops. Finish the earlier cards first.' });
    expect(el.tagName).toBe('DIV');
    expect(screen.queryByRole('button')).toBeNull();
  });

  it('the next bar names the next card and opens it', () => {
    const onOpen = vi.fn();
    const cards = [card(1, 'Intro', { is_completed: true }), card(2, 'Loops')];
    render(<GuidedNextBar cards={cards} nextCardId={2} onOpen={onOpen} />);
    expect(screen.getByText('Loops')).toBeTruthy();
    fireEvent.click(screen.getByRole('button', { name: en.player.guided.open }));
    expect(onOpen).toHaveBeenCalledWith(cards[1]);
  });

  it('says all done when there is no next card', () => {
    render(<GuidedNextBar cards={[card(1, 'Intro', { is_completed: true })]} nextCardId={null} onOpen={() => {}} />);
    expect(screen.getByText(en.player.guided.allDone)).toBeTruthy();
  });

  it('has the same guided strings in Arabic', () => {
    expect(Object.keys(ar.player.guided).sort()).toEqual(Object.keys(en.player.guided).sort());
  });
});
