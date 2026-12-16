import { describe, it, expect, vi, afterEach } from 'vitest';
import { lazy, Suspense } from 'react';
import { render, screen } from '@testing-library/react';
import { readFileSync } from 'node:fs';
import { resolve } from 'node:path';
import { Guard } from '@/components/ErrorBoundary';

// WT-18a: App.tsx keeps three widgets behind VITE_WT_LAZY_WIDGETS (unset = eager static imports).
const appSource = readFileSync(resolve(__dirname, 'App.tsx'), 'utf8');

afterEach(() => vi.unstubAllEnvs());

describe('WT-18a App.tsx wiring', () => {
  it.each(['WelcomeOverlay', 'MasarCompanion', 'PWAPrompt'])('%s: eager import kept, lazy only when the variable is "true"', (name) => {
    expect(appSource).toContain(`import ${name}Eager from "@/components/${name}";`);
    expect(appSource).toContain(
      `const ${name} = import.meta.env.VITE_WT_LAZY_WIDGETS === 'true' ? lazy(() => import("@/components/${name}")) : ${name}Eager;`,
    );
  });

  it('wraps every widget in Suspense and the WT-15 Guard', () => {
    expect(appSource).toContain('<Suspense fallback={null}><Guard scope="widget"><MasarCompanion /></Guard></Suspense>');
    expect(appSource).toContain('<Suspense fallback={null}><Guard scope="widget"><PWAPrompt /></Guard></Suspense>');
    expect(appSource).toMatch(/<Suspense fallback=\{null\}>\s*<Guard scope="widget">\s*<WelcomeOverlay/);
  });
});

describe('WT-18a lazy widget behaviour inside Suspense + Guard', () => {
  it('shows the fallback, then mounts the widget after the chunk loads', async () => {
    const Widget = lazy(() => Promise.resolve({ default: () => <p>widget ready</p> }));
    render(
      <Suspense fallback={<p>loading</p>}>
        <Guard scope="widget"><Widget /></Guard>
      </Suspense>,
    );
    expect(screen.getByText('loading')).toBeTruthy();
    expect(await screen.findByText('widget ready')).toBeTruthy();
  });

  it('a failed chunk load with the boundary on renders nothing and keeps the page', async () => {
    vi.stubEnv('VITE_WT_ERROR_BOUNDARY', 'true');
    const spy = vi.spyOn(console, 'error').mockImplementation(() => {});
    const Broken = lazy(() => Promise.reject(new Error('chunk failed')));
    render(
      <div>
        <p>page stays</p>
        <Suspense fallback={null}>
          <Guard scope="widget"><Broken /></Guard>
        </Suspense>
      </div>,
    );
    expect(await screen.findByText('page stays')).toBeTruthy();
    await vi.waitFor(() => expect(screen.queryByText('chunk failed')).toBeNull());
    spy.mockRestore();
  });
});
