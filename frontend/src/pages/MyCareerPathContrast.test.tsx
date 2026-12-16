import { describe, it, expect, vi } from 'vitest';
import { render, screen } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import MyCareerPath from './MyCareerPath';

const fetchMyPath = vi.fn();

vi.mock('react-i18next', () => ({
  useTranslation: () => ({
    t: (key: string, o?: Record<string, unknown>) => (o && 'n' in o ? `${key}${o.n}` : key),
    i18n: { language: 'en' },
  }),
}));
vi.mock('@/api', () => ({
  careersApi: { fetchMyPath: (...a: unknown[]) => fetchMyPath(...a) },
}));

function stage(id: number, position: number, ms: number[]) {
  return {
    id,
    position,
    title: `Stage ${position}`,
    estimated_weeks: 2,
    milestones: ms.map((m) => ({ id: m, title: `M${m}`, xp_reward: 10, course: null, description: '' })),
  };
}

function renderPage(colorHex: string) {
  fetchMyPath.mockResolvedValue({
    data: {
      career_goal: { slug: 'x', title: 'Goal', icon: 'i', color_hex: colorHex },
      progress_percentage: 50,
      started_at: new Date().toISOString(),
      completed_milestones: [1],
      current_stage: null,
      next_milestone: null,
      xp_earned: 10,
      estimated_days_remaining: 5,
      roadmap: { stages: [stage(1, 1, [1]), stage(2, 2, [2])] },
    },
  });
  const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return render(
    <QueryClientProvider client={qc}>
      <MemoryRouter>
        <MyCareerPath />
      </MemoryRouter>
    </QueryClientProvider>
  );
}

describe('MyCareerPath stage circle contrast', () => {
  it('uses black text on a light career colour', async () => {
    renderPage('#fde047');
    const circle = (await screen.findByText('2')).closest('div') as HTMLElement;
    expect(circle.style.color).toBe('rgb(0, 0, 0)');
    expect(circle.className).not.toContain('text-white');
  });

  it('uses white text on a dark career colour', async () => {
    renderPage('#1d4ed8');
    const circle = (await screen.findByText('2')).closest('div') as HTMLElement;
    expect(circle.style.color).toBe('rgb(255, 255, 255)');
  });

  it('completed stage uses black text on the success green', async () => {
    renderPage('#1d4ed8');
    const check = (await screen.findByText('✓')).closest('div') as HTMLElement;
    expect(check.className).toContain('bg-success');
    expect(check.className).toContain('text-black');
    expect(check.className).not.toContain('text-white');
  });
});
