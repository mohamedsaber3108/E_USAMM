import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import { MemoryRouter, Route, Routes } from 'react-router-dom';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { programDeckSettingsApi } from '@/api/programDeckSettings';
import AdminProgramDeckSettings from './AdminProgramDeckSettings';
import e1En from '@/i18n/modules/e1.en.json';
import e1Ar from '@/i18n/modules/e1.ar.json';

let lang = 'en';

vi.mock('react-i18next', () => ({
  initReactI18next: { type: '3rdParty', init: () => {} },
  useTranslation: () => ({ t: (k: string) => k, i18n: { language: lang } }),
}));
vi.mock('@/components/SEO', () => ({ default: () => null }));
vi.mock('@/api/programDeckSettings', () => ({
  programDeckSettingsApi: { get: vi.fn(), save: vi.fn() },
}));

const api = programDeckSettingsApi as unknown as Record<string, ReturnType<typeof vi.fn>>;
const data = { lectures_count: 12, lecture_minutes: 60, cards_per_lecture: 25, density: 'standard', interaction_level: 'medium', languages: ['en', 'ar'] };

function wrap() {
  const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return render(
    <QueryClientProvider client={qc}>
      <MemoryRouter initialEntries={['/admin/programs/5/deck-settings']}>
        <Routes>
          <Route path="/admin/programs/:id/deck-settings" element={<AdminProgramDeckSettings />} />
        </Routes>
      </MemoryRouter>
    </QueryClientProvider>,
  );
}

beforeEach(() => {
  lang = 'en';
  api.get.mockReset();
  api.save.mockReset();
  api.get.mockResolvedValue({ data });
});

describe('AdminProgramDeckSettings', () => {
  it('loads the program values and saves the edited form', async () => {
    api.save.mockResolvedValue({ data });
    wrap();
    const lectures = await screen.findByLabelText(e1En.e1.lecturesCount);
    expect((lectures as HTMLInputElement).value).toBe('12');
    fireEvent.change(lectures, { target: { value: '8' } });
    fireEvent.change(screen.getByLabelText(e1En.e1.density), { target: { value: 'dense' } });
    fireEvent.click(screen.getByLabelText(e1En.e1.arabic));
    fireEvent.click(screen.getByTestId('e1-save'));
    await waitFor(() => expect(api.save).toHaveBeenCalledWith(5, { ...data, lectures_count: 8, density: 'dense', languages: ['en'] }));
    expect((await screen.findByTestId('e1-message')).textContent).toBe(e1En.e1.saved);
  });

  it('shows the error text when the server refuses the values', async () => {
    api.save.mockRejectedValue({ response: { status: 400 } });
    wrap();
    await screen.findByLabelText(e1En.e1.lecturesCount);
    fireEvent.click(screen.getByTestId('e1-save'));
    expect((await screen.findByTestId('e1-error')).textContent).toBe(e1En.e1.saveError);
  });

  it('says so on 403 (no permission code) and on 404 (flag off)', async () => {
    api.get.mockRejectedValue({ response: { status: 403 } });
    const first = wrap();
    expect((await screen.findByTestId('e1-denied')).textContent).toBe(e1En.e1.noAccess);
    first.unmount();
    api.get.mockRejectedValue({ response: { status: 404 } });
    wrap();
    expect((await screen.findByTestId('e1-off')).textContent).toBe(e1En.e1.notOn);
  });

  it('renders Arabic strings right to left', async () => {
    lang = 'ar';
    wrap();
    expect(await screen.findByLabelText(e1Ar.e1.lecturesCount)).toBeTruthy();
    expect(screen.getByTestId('e1-page').getAttribute('dir')).toBe('rtl');
  });

  it('has the same keys in English and Arabic', () => {
    expect(Object.keys(e1Ar.e1).sort()).toEqual(Object.keys(e1En.e1).sort());
  });
});
