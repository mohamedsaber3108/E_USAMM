import { describe, it, expect, vi } from 'vitest';
import { render } from '@testing-library/react';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { MemoryRouter } from 'react-router-dom';
import AICoach from './AICoach';
import Categories from './Categories';
import LearningOnboardingModal from '@/components/LearningOnboardingModal';

vi.mock('react-i18next', () => ({
  useTranslation: () => ({ t: (key: string) => key, i18n: { language: 'en' } }),
}));
vi.mock('@/components/SEO', () => ({ default: () => null }));
vi.mock('@/contexts/AuthContext', () => ({
  useAuth: () => ({ isAuthenticated: true, isLoading: false, user: { id: 1, email: 'l@example.com' } }),
}));
vi.mock('@/components/CategoryIcon', () => ({
  CategoryIcon: () => null,
  getCategoryColors: () => ({}),
}));
vi.mock('@/components/MasarCharacterFull', () => ({ MasarCharacterFull: () => null }));
vi.mock('@/components/MasarIcon', () => ({
  MasarIcon: () => null,
  MasarIconCompact: () => null,
}));
vi.mock('@/api', () => ({
  categoriesApi: { fetchAll: vi.fn().mockResolvedValue({ data: [] }) },
  aiCoachApi: {
    clearHistory: vi.fn().mockResolvedValue({}),
    getHistory: vi.fn().mockResolvedValue({ data: { messages: [] } }),
    sendMessage: vi.fn().mockResolvedValue({ data: {} }),
    suggestionClick: vi.fn().mockResolvedValue({}),
  },
}));

// prefers-reduced-motion: reduce
window.matchMedia = vi.fn().mockImplementation((query: string) => ({
  matches: query.includes('prefers-reduced-motion'),
  media: query,
  onchange: null,
  addListener: vi.fn(),
  removeListener: vi.fn(),
  addEventListener: vi.fn(),
  removeEventListener: vi.fn(),
  dispatchEvent: vi.fn(),
})) as unknown as typeof window.matchMedia;

const wait = (ms: number) => new Promise((r) => setTimeout(r, ms));
const still = (el: HTMLElement | null) => {
  expect(el).not.toBeNull();
  expect(['', 'none']).toContain((el as HTMLElement).style.transform);
};

function renderPage(ui: React.ReactElement) {
  const queryClient = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return render(
    <QueryClientProvider client={queryClient}>
      <MemoryRouter>{ui}</MemoryRouter>
    </QueryClientProvider>,
  );
}

describe('Endless loops stop under reduced motion (T-26)', () => {
  it('AICoach: background orb stays still', async () => {
    renderPage(<AICoach />);
    await wait(500);
    still(document.querySelector('[class*="w-[500px]"]'));
  });

  it('Categories: header icon stays still', async () => {
    renderPage(<Categories />);
    await wait(500);
    const svg = document.querySelector('h1')!.previousElementSibling!;
    still(svg as HTMLElement);
  });

  it('LearningOnboardingModal: header gradient does not slide', async () => {
    renderPage(<LearningOnboardingModal isOpen onClose={() => {}} />);
    await wait(500);
    const bg = document.querySelector('[class*="opacity-50"]') as HTMLElement;
    expect(bg).not.toBeNull();
    expect(bg.style.backgroundPosition).toMatch(/^0%/);
  });
});
