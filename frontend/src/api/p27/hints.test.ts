import { describe, it, expect, vi, beforeEach } from 'vitest';

const http = vi.hoisted(() => ({ post: vi.fn() }));
vi.mock('../client', () => ({ default: http }));

import { hintsApi, hintsAffectCredit, hintsEnabled, servedHints } from './hints';

beforeEach(() => vi.clearAllMocks());

describe('hintsApi request shape (matches JourneyHintView)', () => {
  it('POSTs an empty body to /courses/<slug>/journey/card/<id>/hint/ and never sends a level', async () => {
    http.post.mockResolvedValue({ data: { level: 1 } });
    await hintsApi.next('js-basics', 42);
    expect(http.post).toHaveBeenCalledTimes(1);
    expect(http.post).toHaveBeenCalledWith('/courses/js-basics/journey/card/42/hint/', {});
  });
});

describe('outline and card helpers', () => {
  it('hintsEnabled and hintsAffectCredit are true only for exactly true', () => {
    expect(hintsEnabled({ hint_ladders: true } as never)).toBe(true);
    expect(hintsEnabled({ hint_ladders: 'yes' } as never)).toBe(false);
    expect(hintsEnabled(null)).toBe(false);
    expect(hintsAffectCredit({ hints_affect_credit: true } as never)).toBe(true);
    expect(hintsAffectCredit({ hints_affect_credit: false } as never)).toBe(false);
    expect(hintsAffectCredit({} as never)).toBe(false);
  });

  it('servedHints returns the list only for the same card', () => {
    const list = [{ level: 1 }];
    expect(servedHints({ id: 7, hints_served: list } as never, 7)).toBe(list);
    expect(servedHints({ id: 6, hints_served: list } as never, 7)).toEqual([]);
    expect(servedHints({ id: 7 } as never, 7)).toEqual([]);
    expect(servedHints(null, 7)).toEqual([]);
  });
});
