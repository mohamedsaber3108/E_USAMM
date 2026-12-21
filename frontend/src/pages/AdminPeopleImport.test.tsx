import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import i18n from '@/i18n';

const undoable = vi.fn();
const undo = vi.fn();
const options = vi.fn();
vi.mock('@/api/admin', () => ({
  adminApi: {
    peopleImport: {
      undoable: (...a: unknown[]) => undoable(...a),
      undo: (...a: unknown[]) => undo(...a),
      options: (...a: unknown[]) => options(...a),
    },
  },
}));
vi.mock('@/contexts/AuthContext', () => ({ useAuth: () => ({ user: { is_staff: true, is_superuser: false } }) }));
vi.mock('@/components/SEO', () => ({ default: () => null }));
vi.mock('sonner', () => ({ toast: { error: vi.fn(), success: vi.fn() } }));

import AdminPeopleImport from './AdminPeopleImport';

const batch = (over: Record<string, unknown> = {}) => ({
  id: 7, status: 'committed', kind: 'paste', counts: { total: 12 }, action: 'create', progress: {},
  undo_deadline: '2099-01-01T10:00:00Z', approval_id: null, committed_at: '2098-12-31T10:00:00Z', ...over,
});

function renderPage() {
  const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return render(
    <MemoryRouter>
      <QueryClientProvider client={qc}>
        <AdminPeopleImport />
      </QueryClientProvider>
    </MemoryRouter>,
  );
}

describe('AdminPeopleImport', () => {
  beforeEach(async () => {
    undoable.mockReset();
    undo.mockReset();
    options.mockReset();
    options.mockResolvedValue({ data: { courses: [], courses_more: false, tags: [], segments: [], packages: [] } });
    await i18n.changeLanguage('en');
  });

  it('shows the import form and the batches that can still be undone', async () => {
    undoable.mockResolvedValue({ data: { results: [batch()] } });
    renderPage();
    expect(await screen.findByTestId('people-import')).toBeTruthy();
    expect(await screen.findByText(/Import 7: 12 people/)).toBeTruthy();
    expect(screen.getByRole('link', { name: 'Back to users' }).getAttribute('href')).toBe('/admin/users');
  });

  it('undoes a batch and asks for the list again', async () => {
    undoable.mockResolvedValue({ data: { results: [batch()] } });
    undo.mockResolvedValue({ data: batch({ status: 'undone' }) });
    renderPage();
    fireEvent.click(await screen.findByRole('button', { name: 'Undo import 7' }));
    await waitFor(() => expect(undo).toHaveBeenCalledWith(7));
    await waitFor(() => expect(undoable).toHaveBeenCalledTimes(2));
  });

  it('says there is nothing to undo', async () => {
    undoable.mockResolvedValue({ data: { results: [] } });
    renderPage();
    expect(await screen.findByText('No import can be undone now.')).toBeTruthy();
  });

  it('says it is off on 404 and staff only on 403, with no form', async () => {
    undoable.mockRejectedValue(Object.assign(new Error('off'), { response: { status: 404 } }));
    const first = renderPage();
    expect(await screen.findByText('People import is not turned on yet.')).toBeTruthy();
    expect(screen.queryByTestId('people-import')).toBeNull();
    first.unmount();
    undoable.mockRejectedValue(Object.assign(new Error('no'), { response: { status: 403 } }));
    renderPage();
    expect(await screen.findByText('Only staff can use this page.')).toBeTruthy();
  });

  it('renders Arabic text and rtl', async () => {
    await i18n.changeLanguage('ar');
    undoable.mockResolvedValue({ data: { results: [] } });
    const { container } = renderPage();
    expect(await screen.findByText('لا يوجد استيراد يمكن التراجع عنه الآن.')).toBeTruthy();
    expect(container.querySelector('[dir]')?.getAttribute('dir')).toBe('rtl');
  });
});

describe('people import template (owner request 2026-12-21)', () => {
  it('has headers the importer maps by itself, in EN and AR, with a BOM for Excel', async () => {
    const { importTemplateCsv } = await import('@/components/admin/PeopleImport');
    const en = importTemplateCsv('en');
    const ar = importTemplateCsv('ar');
    expect(en.charCodeAt(0)).toBe(0xfeff);
    expect(en).toContain('first_name,last_name,email,phone');
    expect(ar).toContain('البريد الإلكتروني');
    expect(ar).toContain('رقم الهاتف');
  });
});
