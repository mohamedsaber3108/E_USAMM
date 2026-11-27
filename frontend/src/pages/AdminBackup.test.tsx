import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import en from '@/i18n/en.json';
import ar from '@/i18n/ar.json';
import AdminBackup from './AdminBackup';

// eslint-disable-next-line @typescript-eslint/no-explicit-any
type Any = any;

const mocks = vi.hoisted(() => ({
  user: { is_staff: true, is_superuser: false } as Any,
  get: vi.fn(),
  record: vi.fn(),
}));

// Real en.json text, with {{vars}} filled in like i18next does.
const fakeT = (key: string, opts?: Record<string, unknown>) => {
  let text: Any = en;
  const parts = key.split('.');
  if (opts && typeof opts.count === 'number') parts[parts.length - 1] += opts.count === 1 ? '_one' : '_other';
  for (const part of parts) text = text?.[part];
  if (typeof text !== 'string') return key;
  return Object.entries(opts ?? {}).reduce((s, [k, v]) => s.replace(`{{${k}}}`, String(v)), text);
};

vi.mock('react-i18next', () => ({
  useTranslation: () => ({ t: fakeT, i18n: { language: 'en' } }),
}));
vi.mock('@/components/SEO', () => ({ default: () => null }));
vi.mock('@/contexts/AuthContext', () => ({
  useAuth: () => ({ user: mocks.user, isLoading: false, isAuthenticated: true }),
}));
vi.mock('@/api/admin', () => ({
  adminApi: { backupStatus: { get: mocks.get, record: mocks.record } },
}));

const summary = (state: string, extra: object = {}) => ({
  state,
  last: null,
  last_ok: null,
  days_since_ok: null,
  max_age_days: 2,
  ...extra,
});

const STATUS = {
  backup: summary('ok', {
    last: { at: '2026-11-26T10:00:00Z', ok: true, note: 'nightly' },
    last_ok: { at: '2026-11-26T10:00:00Z' },
    days_since_ok: 1,
  }),
  restore_test: summary('never', { max_age_days: 90 }),
};

function renderPage() {
  const qc = new QueryClient({ defaultOptions: { queries: { retry: false }, mutations: { retry: false } } });
  return render(
    <QueryClientProvider client={qc}>
      <MemoryRouter>
        <AdminBackup />
      </MemoryRouter>
    </QueryClientProvider>,
  );
}

beforeEach(() => {
  mocks.user = { is_staff: true, is_superuser: false };
  mocks.get.mockReset().mockResolvedValue({ data: STATUS });
  mocks.record.mockReset().mockResolvedValue({ data: STATUS });
});

describe('AdminBackup', () => {
  it('has the same keys in en and ar, and ar has no English letters', () => {
    const en_ = (en as Any).adminBackup;
    const ar_ = (ar as Any).adminBackup;
    const base = (o: object) => [...new Set(Object.keys(o).map((k) => k.replace(/_(zero|one|two|few|many|other)$/, '')))].sort();
    expect(base(ar_)).toEqual(base(en_));
    for (const k of ['daysSince', 'maxAge']) {
      for (const form of ['zero', 'one', 'two', 'few', 'many', 'other']) expect(ar_[`${k}_${form}`]).toBeTruthy();
    }
    expect(Object.keys(ar_.state).sort()).toEqual(Object.keys(en_.state).sort());
    const flat = [...Object.values(ar_).filter((v) => typeof v === 'string'), ...Object.values(ar_.state)] as string[];
    for (const text of flat) expect(text.replace(/\{\{\w+\}\}/g, '')).not.toMatch(/[A-Za-z]/);
  });

  it('staff see both states, the hand-typed warning, and no form', async () => {
    renderPage();
    expect(await screen.findByText('Looks fine.')).toBeTruthy();
    expect(screen.getByText('No entry yet.')).toBeTruthy();
    expect(screen.getByText(/typed in by hand\. Nothing checks the backups/)).toBeTruthy();
    expect(screen.getByText('Only a superuser can add an entry.')).toBeTruthy();
    expect(screen.queryByRole('button', { name: 'Save entry' })).toBeNull();
  });

  it('superuser sees the secrets warning and saves an entry', async () => {
    mocks.user = { is_staff: true, is_superuser: true };
    renderPage();
    await screen.findByText('Looks fine.');
    expect(screen.getByText('Never type a password, a key or a secret path here.')).toBeTruthy();
    fireEvent.change(screen.getByLabelText('What happened'), { target: { value: 'restore_test' } });
    fireEvent.change(screen.getByLabelText('Short note (up to 200 letters)'), { target: { value: ' scratch DB ok ' } });
    fireEvent.click(screen.getByRole('button', { name: 'Save entry' }));
    await waitFor(() =>
      expect(mocks.record).toHaveBeenCalledWith({ kind: 'restore_test', ok: true, note: 'scratch DB ok' }),
    );
    expect(await screen.findByText('Saved.')).toBeTruthy();
    expect(screen.getByRole('status').textContent).toBe('Saved.');
  });

  it('shows an error when saving fails', async () => {
    mocks.user = { is_staff: true, is_superuser: true };
    mocks.record.mockRejectedValue(new Error('400'));
    renderPage();
    await screen.findByText('Looks fine.');
    fireEvent.click(screen.getByRole('button', { name: 'Save entry' }));
    expect((await screen.findByRole('alert')).textContent).toContain('Could not save');
  });

  it('shows nothing to a learner who is not staff', () => {
    mocks.user = { is_staff: false, is_superuser: false };
    const { container } = renderPage();
    expect(container.textContent).toBe('');
    expect(mocks.get).not.toHaveBeenCalled();
  });

  it('shows the plural day texts', async () => {
    renderPage();
    expect(await screen.findByText('Should be done at least every 2 days.')).toBeTruthy();
    expect(screen.getByText('(1 day ago)')).toBeTruthy();
  });
});
