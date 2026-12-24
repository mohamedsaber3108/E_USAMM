/**
 * E0-5: when the server refuses, each page shows an error with a retry and
 * never an empty state. Every request through the shared axios client fails.
 */
import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { HelmetProvider } from 'react-helmet-async';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import type { ComponentType } from 'react';

import client from '@/api/client';
import Badges from './Badges';
import CareerPaths from './CareerPaths';
import Categories from './Categories';
import Challenges from './Challenges';
import Dashboard from './Dashboard';
import LearningPaths from './LearningPaths';
import MyLearning from './MyLearning';

vi.mock('@/contexts/AuthContext', () => ({
  useAuth: () => ({
    isAuthenticated: true, isLoading: false,
    user: { id: 1, email: 'l@example.com', first_name: 'L', role: 'learner' },
  }),
}));
vi.mock('react-i18next', async (orig) => ({
  ...((await orig()) as object),
  useTranslation: () => ({ t: (k: string, o?: unknown) => (typeof o === 'string' ? o : k), i18n: { language: 'en', changeLanguage: vi.fn() } }),
  Trans: ({ children }: { children: unknown }) => children,
}));

const PAGES: [string, ComponentType, string][] = [
  ['Badges', Badges, 'badges-error'],
  ['CareerPaths', CareerPaths, 'careers-error'],
  ['Categories', Categories, 'categories-error'],
  ['Challenges', Challenges, 'challenges-error'],
  ['Dashboard', Dashboard, 'dashboard-error'],
  ['LearningPaths', LearningPaths, 'paths-error'],
  ['MyLearning', MyLearning, 'mylearning-error'],
];

let calls = 0;
const original = client.defaults.adapter;

beforeEach(() => {
  calls = 0;
  client.defaults.adapter = (config) => {
    calls += 1;
    return Promise.reject(Object.assign(new Error('refused'), { config, response: { status: 503, data: {} } }));
  };
});
afterEach(() => {
  client.defaults.adapter = original;
});

describe.each(PAGES)('%s when the server refuses', (_name, Page, testId) => {
  it('shows an error with a retry, not an empty state', async () => {
    const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
    render(
      <HelmetProvider>
        <QueryClientProvider client={qc}>
          <MemoryRouter>
            <Page />
          </MemoryRouter>
        </QueryClientProvider>
      </HelmetProvider>,
    );
    const box = await screen.findByTestId(testId, {}, { timeout: 4000 });
    const before = calls;
    fireEvent.click(box.querySelector('button') as HTMLButtonElement);
    await waitFor(() => expect(calls).toBeGreaterThan(before));
  });
});
