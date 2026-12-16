import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest';
import { render, screen } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';

const data = vi.hoisted(() => ({ items: [] as unknown[] }));

vi.mock('@/contexts/AuthContext', () => ({ useAuth: () => ({ isAuthenticated: true }) }));
vi.mock('@/api', () => ({
  aiCoachApi: { getSuggestions: () => Promise.resolve({ data: data.items }) },
}));
vi.mock('react-i18next', () => ({
  useTranslation: () => ({ t: (k: string) => k, i18n: { language: 'en' } }),
}));
vi.mock('@/components/MasarCharacterFull', () => ({
  MasarCharacterFull: () => <div data-testid="masar-art" />,
}));

import MasarSuggestions from '@/components/MasarSuggestions';
import { writeMotionData } from '@/lib/motionData';

const course = { id: 1, slug: 'sql', title: 'SQL Basics', reason: 'Because', thumbnail: '/t.jpg' };

function renderIt() {
  const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return render(
    <QueryClientProvider client={qc}>
      <MemoryRouter>
        <MasarSuggestions />
      </MemoryRouter>
    </QueryClientProvider>,
  );
}

describe('MasarSuggestions with save data (WT-22)', () => {
  beforeEach(() => {
    window.localStorage.clear();
  });
  afterEach(() => {
    vi.unstubAllEnvs();
  });

  it('flag set, save data on: thumbnail skipped, letter hidden from the link name', async () => {
    vi.stubEnv('VITE_WT_MOTION_DATA', '1');
    writeMotionData({ saveData: true });
    data.items = [course];
    const { container } = renderIt();
    const link = await screen.findByRole('link', { name: /SQL Basics/ });
    expect(container.querySelector('img')).toBeNull();
    expect(link.querySelector('[aria-hidden="true"]')?.textContent).toBe('S');
    expect(link.textContent).toContain('S');
    expect(link.getAttribute('href')).toBe('/courses/sql');
  });

  it('flag set, save data off: thumbnail is shown', async () => {
    vi.stubEnv('VITE_WT_MOTION_DATA', '1');
    writeMotionData({ saveData: false });
    data.items = [course];
    const { container } = renderIt();
    await screen.findByRole('link', { name: /SQL Basics/ });
    expect(container.querySelector('img')?.getAttribute('src')).toBe('/t.jpg');
  });

  it('flag unset: unchanged even if the user setting says save data', async () => {
    vi.stubEnv('VITE_WT_MOTION_DATA', '');
    window.localStorage.setItem('motionData', JSON.stringify({ saveData: true }));
    data.items = [course];
    const { container } = renderIt();
    const link = await screen.findByRole('link', { name: /SQL Basics/ });
    expect(container.querySelector('img')?.getAttribute('src')).toBe('/t.jpg');
    expect(link.querySelector('[aria-hidden]')).toBeNull();
  });

  it('empty state: art and its wrapper are skipped on save data, kept otherwise', async () => {
    vi.stubEnv('VITE_WT_MOTION_DATA', '1');
    data.items = [];
    writeMotionData({ saveData: true });
    const a = renderIt();
    await screen.findByRole('link', { name: /Talk to Masar/ });
    expect(screen.queryByTestId('masar-art')).toBeNull();
    expect(a.container.querySelector('.flex-shrink-0')).toBeNull();
    a.unmount();

    writeMotionData({ saveData: false });
    const b = renderIt();
    await screen.findByRole('link', { name: /Talk to Masar/ });
    expect(screen.getByTestId('masar-art')).toBeTruthy();
    expect(b.container.querySelector('.flex-shrink-0')).not.toBeNull();
  });

  it('empty state, flag unset: art stays', async () => {
    vi.stubEnv('VITE_WT_MOTION_DATA', '');
    window.localStorage.setItem('motionData', JSON.stringify({ saveData: true }));
    data.items = [];
    renderIt();
    await screen.findByRole('link', { name: /Talk to Masar/ });
    expect(screen.getByTestId('masar-art')).toBeTruthy();
  });
});
