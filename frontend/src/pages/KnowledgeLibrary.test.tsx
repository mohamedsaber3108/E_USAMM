import { describe, it, expect, vi } from 'vitest';
import { render, screen } from '@testing-library/react';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import en from '@/i18n/en.json';
import ar from '@/i18n/ar.json';
import KnowledgeLibrary from './KnowledgeLibrary';

vi.mock('react-i18next', () => ({
  initReactI18next: { type: '3rdParty', init: () => {} },
  useTranslation: () => ({
    t: (key: string) => {
      const v = key.split('.').reduce<unknown>((o, k) => (o as Record<string, unknown>)?.[k], en);
      return typeof v === 'string' ? v : key;
    },
    i18n: { language: 'en' },
  }),
}));

vi.mock('@/components/SEO', () => ({ default: () => null }));

vi.mock('@/api/client', () => ({
  default: {
    get: vi.fn().mockRejectedValue({ response: { status: 403 } }),
  },
}));

describe('KnowledgeLibrary when the library is off', () => {
  it('a 403 on sources shows the not-available text, not an error or blank list', async () => {
    const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
    render(
      <QueryClientProvider client={qc}>
        <KnowledgeLibrary />
      </QueryClientProvider>,
    );
    expect(await screen.findByText(en.knowledgeLibrary.unavailableTitle)).toBeTruthy();
    expect(screen.getByText(en.knowledgeLibrary.unavailableBody)).toBeTruthy();
  });

  it('has the same keys in Arabic', () => {
    expect(Object.keys(ar.knowledgeLibrary)).toEqual(Object.keys(en.knowledgeLibrary));
  });
});
