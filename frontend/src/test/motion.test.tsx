import { describe, it, expect, vi } from 'vitest';
import { render, screen, waitFor } from '@testing-library/react';
import { motion, LoopPauseContext, staticValues, calmVariants } from '@/lib/motion';
import { loadingDots } from '@/lib/animations';

window.matchMedia = vi.fn().mockImplementation((query: string) => ({
  matches: false,
  media: query,
  onchange: null,
  addListener: vi.fn(),
  removeListener: vi.fn(),
  addEventListener: vi.fn(),
  removeEventListener: vi.fn(),
  dispatchEvent: vi.fn(),
})) as unknown as typeof window.matchMedia;

describe('lib/motion (T-26)', () => {
  it('staticValues keeps the first keyframe and drops transition', () => {
    expect(staticValues({ opacity: [0.3, 1, 0.3], y: 5, transition: { repeat: Infinity } })).toEqual({ opacity: 0.3, y: 5 });
  });

  it('calmVariants calms a function variant that takes custom', () => {
    const calmed = calmVariants(loadingDots) as Record<string, (i: number) => unknown>;
    expect(calmed.animate(2)).toEqual({ opacity: 0.3, y: 0, transition: { duration: 0 } });
  });

  it('calmVariants leaves a finite variant alone', () => {
    const finite = { animate: { opacity: [0, 1], transition: { repeat: 2 } } };
    expect(calmVariants(finite)).toEqual(finite);
  });

  it('paused context stops repeat Infinity but not a finite repeat', async () => {
    render(
      <LoopPauseContext.Provider value={true}>
        <motion.div data-testid="loop" animate={{ opacity: [0.2, 1] }} transition={{ duration: 0, repeat: Infinity }} />
        <motion.div data-testid="finite" animate={{ opacity: [0.2, 1] }} transition={{ duration: 0, repeat: 2 }} />
      </LoopPauseContext.Provider>,
    );
    await waitFor(() => expect(screen.getByTestId('loop').style.opacity).toBe('0.2'));
    await waitFor(() => expect(screen.getByTestId('finite').style.opacity).toBe('1'));
  });
});
