import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest';
import { render, screen, fireEvent, act } from '@testing-library/react';
import en from '@/i18n/modules/wt-22.en.json';
import ar from '@/i18n/modules/wt-22.ar.json';
import en40 from '@/i18n/modules/wt-40.en.json';
import ar40 from '@/i18n/modules/wt-40.ar.json';

const os = vi.hoisted(() => ({ v: false }));
const seen: string[] = [];
vi.mock('framer-motion', async () => {
  const actual = await vi.importActual<typeof import('framer-motion')>('framer-motion');
  return {
    ...actual,
    useReducedMotion: () => os.v,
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
      const dict = (lang.v === 'ar' ? { ...ar, ...ar40 } : { ...en, ...en40 }) as Record<string, unknown>;
      const v = key.split('.').reduce<unknown>((o, k) => (o as Record<string, unknown>)?.[k], dict);
      return typeof v === 'string' ? v : key;
    },
  }),
}));

import { MotionRoot } from '@/components/MotionRoot';
import MotionDataSection from '@/components/MotionDataSection';
import { OptimizedImage } from '@/components/OptimizedImage';
import { MOTION_DATA_KEY, readMotionData, writeMotionData } from '@/lib/motionData';
import { readSaveDataSetting, resolveSaveData } from '@/lib/dataSaver';

const html = () => document.documentElement.classList.contains('wt-reduce-motion');

function setConnection(saveData: boolean | undefined) {
  Object.defineProperty(navigator, 'connection', {
    value: saveData === undefined ? undefined : { saveData },
    configurable: true,
  });
}

describe('WT-22 save data', () => {
  beforeEach(() => {
    seen.length = 0;
    window.localStorage.clear();
    setConnection(undefined);
    vi.stubEnv('VITE_WT_MOTION_DATA', '1');
    (globalThis as unknown as { IntersectionObserver: unknown }).IntersectionObserver = class {
      observe() {}
      disconnect() {}
      unobserve() {}
    };
  });
  afterEach(() => {
    vi.unstubAllEnvs();
    document.documentElement.classList.remove('wt-reduce-motion');
    setConnection(undefined);
  });

  // reduce motion x save data. Motion is off when either is on; save data never turns it on.
  it.each([
    { reduce: false, save: false, off: false },
    { reduce: false, save: true, off: true },
    { reduce: true, save: false, off: true },
    { reduce: true, save: true, off: true },
  ])('reduce=$reduce save=$save -> motion off=$off', ({ reduce, save, off }) => {
    writeMotionData({ reduceMotion: reduce, saveData: save });
    render(<MotionRoot><span /></MotionRoot>);
    expect(html()).toBe(off);
    expect(seen).toContain(off ? 'always' : 'user');
    expect(seen).not.toContain('never');
  });

  it('device saveData is used only when the user set nothing', () => {
    setConnection(true);
    expect(readSaveDataSetting()).toBeUndefined();
    expect(resolveSaveData()).toBe(true);
    writeMotionData({ saveData: false });
    expect(resolveSaveData()).toBe(false);
    render(<MotionRoot><span /></MotionRoot>);
    expect(html()).toBe(false);
  });

  it('device saveData true with nothing stored turns motion off', () => {
    setConnection(true);
    render(<MotionRoot><span /></MotionRoot>);
    expect(html()).toBe(true);
  });

  // OS "reduce motion" on: the app keeps following it ("user"). Save data still only turns motion down.
  it.each([
    { save: false, off: false, mode: 'user' },
    { save: true, off: true, mode: 'always' },
  ])('OS reduce on, save=$save -> class off=$off, mode $mode', ({ save, off, mode }) => {
    os.v = true;
    try {
      writeMotionData({ saveData: save });
      render(<MotionRoot><span /></MotionRoot>);
      expect(html()).toBe(off);
      expect(seen).toContain(mode);
      expect(seen).not.toContain('never');
    } finally {
      os.v = false;
    }
  });

  it('a throwing navigator.connection getter is safe', () => {
    Object.defineProperty(navigator, 'connection', {
      get: () => {
        throw new Error('blocked');
      },
      configurable: true,
    });
    expect(resolveSaveData()).toBe(false);
    render(<MotionRoot><span /></MotionRoot>);
    expect(html()).toBe(false);
  });

  it('navigator.connection missing is safe', () => {
    setConnection(undefined);
    expect(resolveSaveData()).toBe(false);
  });

  it('writes merge: saveData keeps reduceMotion and the other way round', () => {
    writeMotionData({ reduceMotion: true });
    writeMotionData({ saveData: true });
    expect(readMotionData()).toEqual({ reduceMotion: true, saveData: true });
    writeMotionData({ saveData: false });
    expect(readMotionData()).toEqual({ reduceMotion: true, saveData: false });
  });

  it('flag unset: no storage read, no navigator.connection read, no change', () => {
    vi.stubEnv('VITE_WT_MOTION_DATA', '');
    window.localStorage.setItem(MOTION_DATA_KEY, JSON.stringify({ saveData: true }));
    const get = vi.spyOn(Storage.prototype, 'getItem');
    const conn = vi.fn(() => ({ saveData: true }));
    Object.defineProperty(navigator, 'connection', { get: conn, configurable: true });
    render(<MotionRoot><OptimizedImage src="/a.jpg" alt="a" priority /></MotionRoot>);
    expect(get).not.toHaveBeenCalled();
    expect(conn).not.toHaveBeenCalled();
    expect(html()).toBe(false);
    expect(seen).toContain('user');
    expect(screen.getByAltText('a').getAttribute('loading')).toBe('eager');
    get.mockRestore();
  });

  it('OptimizedImage: priority image is eager when save data is off', () => {
    render(<OptimizedImage src="/a.jpg" alt="a" priority />);
    expect(screen.getByAltText('a').getAttribute('loading')).toBe('eager');
  });

  it('OptimizedImage: save data on, a priority image is not loaded until near the screen', () => {
    writeMotionData({ saveData: true });
    render(<OptimizedImage src="/a.jpg" alt="a" priority />);
    expect(screen.queryByAltText('a')).toBeNull();
  });

  it.each(['en', 'ar'] as const)('Profile section has the Save data toggle in %s', l => {
    lang.v = l;
    render(<MotionRoot><MotionDataSection /></MotionRoot>);
    const dict = (l === 'ar' ? ar : en).wt22;
    expect(dict.saveData.label.length).toBeGreaterThan(0);
    const sw = screen.getByRole('switch', { name: dict.saveData.label });
    expect(sw.getAttribute('aria-checked')).toBe('false');
    act(() => {
      fireEvent.click(sw);
    });
    expect(readMotionData().saveData).toBe(true);
    expect(screen.getByRole('switch', { name: dict.saveData.label }).getAttribute('aria-checked')).toBe('true');
    expect(html()).toBe(true);
    lang.v = 'en';
  });

  it('toggle shows the device default and keeps reduceMotion when written', () => {
    setConnection(true);
    writeMotionData({ reduceMotion: true });
    render(<MotionRoot><MotionDataSection /></MotionRoot>);
    const sw = screen.getByRole('switch', { name: en.wt22.saveData.label });
    expect(sw.getAttribute('aria-checked')).toBe('true');
    act(() => {
      fireEvent.click(sw);
    });
    expect(readMotionData()).toEqual({ reduceMotion: true, saveData: false });
  });
});
