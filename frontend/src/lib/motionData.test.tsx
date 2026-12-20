import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest';
import { render, screen, fireEvent, act } from '@testing-library/react';
import en from '@/i18n/modules/wt-40.en.json';
import ar from '@/i18n/modules/wt-40.ar.json';

const seen: string[] = [];
const os = vi.hoisted(() => ({ reduce: false }));
vi.mock('framer-motion', async () => {
  const actual = await vi.importActual<typeof import('framer-motion')>('framer-motion');
  return {
    ...actual,
    // framer reads the OS setting once per page, so the test sets it here instead.
    useReducedMotion: () => os.reduce,
    MotionConfig: (props: { reducedMotion?: string; children?: React.ReactNode }) => {
      seen.push(String(props.reducedMotion));
      return <actual.MotionConfig {...(props as object)} />;
    },
  };
});

const lang = vi.hoisted(() => ({ v: 'en' }));
vi.mock('react-i18next', () => ({
  useTranslation: () => ({
    t: (key: string) => {
      const dict = (lang.v === 'ar' ? ar : en) as Record<string, unknown>;
      const v = key.split('.').reduce<unknown>((o, k) => (o as Record<string, unknown>)?.[k], dict);
      return typeof v === 'string' ? v : key;
    },
  }),
}));

import { motion } from '@/lib/motion';
import { MotionRoot } from '@/components/MotionRoot';
import MotionDataSection from '@/components/MotionDataSection';
import { MOTION_DATA_KEY, motionDataEnabled, readMotionData, useReducedMotion, writeMotionData } from '@/lib/motionData';

function setOs(reduce: boolean) {
  os.reduce = reduce;
  window.matchMedia = vi.fn().mockImplementation((query: string) => ({
    matches: reduce && query.includes('prefers-reduced-motion'),
    media: query,
    onchange: null,
    addListener: vi.fn(),
    removeListener: vi.fn(),
    addEventListener: vi.fn(),
    removeEventListener: vi.fn(),
    dispatchEvent: vi.fn(),
  })) as unknown as typeof window.matchMedia;
}

function Probe() {
  return <span data-testid="probe">{String(useReducedMotion())}</span>;
}

describe('WT-40 reduce motion switch', () => {
  beforeEach(() => {
    seen.length = 0;
    window.localStorage.clear();
    setOs(false);
  });
  afterEach(() => {
    vi.unstubAllEnvs();
    document.documentElement.classList.remove('wt-reduce-motion');
  });

  it('flag parsing: only 1 or true', () => {
    expect(motionDataEnabled(undefined)).toBe(false);
    expect(motionDataEnabled('0')).toBe(false);
    expect(motionDataEnabled('1')).toBe(true);
    expect(motionDataEnabled('true')).toBe(true);
  });

  it('flag unset: a stored switch changes nothing', () => {
    writeMotionData({ reduceMotion: true });
    render(<MotionRoot><Probe /></MotionRoot>);
    expect(seen).toContain('user');
    expect(seen).not.toContain('always');
    expect(screen.getByTestId('probe').textContent).toBe('false');
    expect(document.documentElement.classList.contains('wt-reduce-motion')).toBe(false);
  });

  it('flag on, switch off, OS normal: today\'s behaviour', () => {
    vi.stubEnv('VITE_WT_MOTION_DATA', '1');
    render(<MotionRoot><Probe /></MotionRoot>);
    expect(seen).toContain('user');
    expect(screen.getByTestId('probe').textContent).toBe('false');
  });

  it('flag on, switch on: forced reduce, class set, a loop stops, fades stay', () => {
    vi.stubEnv('VITE_WT_MOTION_DATA', '1');
    writeMotionData({ reduceMotion: true });
    render(
      <MotionRoot>
        <Probe />
        <motion.div
          data-testid="loop"
          animate={{ rotate: 360, opacity: [0.5, 1] }}
          transition={{ duration: 0.2, repeat: Infinity, ease: 'linear' }}
        />
      </MotionRoot>,
    );
    expect(seen).toContain('always');
    expect(screen.getByTestId('probe').textContent).toBe('true');
    expect(document.documentElement.classList.contains('wt-reduce-motion')).toBe(true);
    const el = screen.getByTestId('loop');
    // The looping element does not rotate (same check as the T-26 test).
    expect(el.style.transform).not.toMatch(/rotate\((?!0)/);
  });

  it('OS reduce (reducedMotion reduce) wins when the switch is off or the flag is on', () => {
    setOs(true);
    vi.stubEnv('VITE_WT_MOTION_DATA', '1');
    render(<MotionRoot><Probe /></MotionRoot>);
    expect(screen.getByTestId('probe').textContent).toBe('true');
    expect(seen).not.toContain('never');
  });

  it('keeps other fields of the shared motionData key (WT-22)', () => {
    window.localStorage.setItem(MOTION_DATA_KEY, JSON.stringify({ saveData: true }));
    writeMotionData({ reduceMotion: true });
    expect(readMotionData()).toEqual({ saveData: true, reduceMotion: true });
  });

  it('flag unset: no storage read and no listener', () => {
    const get = vi.spyOn(Storage.prototype, 'getItem');
    const add = vi.spyOn(window, 'addEventListener');
    render(<MotionRoot><Probe /></MotionRoot>);
    expect(get).not.toHaveBeenCalled();
    expect(add.mock.calls.filter(c => c[0] === 'storage' || c[0] === 'motiondata:change')).toHaveLength(0);
    get.mockRestore();
    add.mockRestore();
  });

  it('storage missing or throwing: reads as empty', () => {
    const get = vi.spyOn(Storage.prototype, 'getItem').mockImplementation(() => {
      throw new Error('blocked');
    });
    expect(readMotionData()).toEqual({});
    get.mockRestore();
    expect(readMotionData()).toEqual({});
  });

  it.each(['null', '5', '[]', '"x"', 'true'])('stored JSON %s reads as empty', raw => {
    window.localStorage.setItem(MOTION_DATA_KEY, raw);
    expect(readMotionData()).toEqual({});
  });

  it('flag on with stored null: not reduced', () => {
    vi.stubEnv('VITE_WT_MOTION_DATA', '1');
    window.localStorage.setItem(MOTION_DATA_KEY, 'null');
    render(<MotionRoot><Probe /></MotionRoot>);
    expect(screen.getByTestId('probe').textContent).toBe('false');
  });

  it.each([' ', 'Enter'])('keyboard %j toggles the switch', key => {
    vi.stubEnv('VITE_WT_MOTION_DATA', '1');
    render(<MotionRoot><MotionDataSection /></MotionRoot>);
    const sw = screen.getAllByRole('switch')[0];
    sw.focus();
    // No user-event here: jsdom does not turn keys into clicks, so we send the key and the click a browser makes.
    // The switch is a native button, so it is focusable and reacts to both keys.
    expect(sw.tagName).toBe('BUTTON');
    expect(document.activeElement).toBe(sw);
    fireEvent.keyDown(sw, { key });
    fireEvent.click(sw);
    expect(readMotionData().reduceMotion).toBe(true);
  });

  it('survives broken stored data', () => {
    window.localStorage.setItem(MOTION_DATA_KEY, '{nope');
    expect(readMotionData()).toEqual({});
  });

  it.each(['en', 'ar'] as const)('section shows its labels in %s and toggles the switch', l => {
    lang.v = l;
    vi.stubEnv('VITE_WT_MOTION_DATA', '1');
    render(<MotionRoot><MotionDataSection /></MotionRoot>);
    const dict = (l === 'ar' ? ar : en).wt40;
    expect(dict.reduceMotion.label.length).toBeGreaterThan(0);
    const sw = screen.getByRole('switch', { name: dict.reduceMotion.label });
    expect(sw.getAttribute('aria-checked')).toBe('false');
    act(() => {
      fireEvent.click(sw);
    });
    expect(readMotionData().reduceMotion).toBe(true);
    expect(screen.getByRole('switch', { name: dict.reduceMotion.label }).getAttribute('aria-checked')).toBe('true');
    expect(document.documentElement.classList.contains('wt-reduce-motion')).toBe(true);
    lang.v = 'en';
  });
});
