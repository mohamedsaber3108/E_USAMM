import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen, waitFor, fireEvent } from '@testing-library/react';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { MemoryRouter, Route, Routes } from 'react-router-dom';
import en from '@/i18n/en.json';
import ar from '@/i18n/ar.json';
import AdminPackages from './AdminPackages';
import { pricingAdminApi } from '@/api';
import { poundsToMinor, minorToPounds } from '@/admin/packages/money';

let mockUser: { id?: number; is_staff: boolean; is_superuser: boolean } | null = null;
let mockLang = 'en';

vi.mock('@/contexts/AuthContext', () => ({
  useAuth: () => ({ user: mockUser, isLoading: false }),
}));
vi.mock('react-i18next', () => ({
  useTranslation: () => ({
    t: (key: string) => key,
    i18n: { language: mockLang },
  }),
}));
vi.mock('@/components/SEO', () => ({ default: () => null }));
vi.mock('@/api', () => ({
  pricingAdminApi: {
    features: vi.fn(),
    packages: vi.fn(),
    versions: vi.fn(),
    compare: vi.fn(),
    clone: vi.fn(),
    saveMatrix: vi.fn(),
    savePrices: vi.fn(),
    publish: vi.fn(),
    decide: vi.fn(),
  },
}));

const api = vi.mocked(pricingAdminApi);

const defs = [
  { id: 1, key: 'ai.chat', name: 'AI chat', name_ar: 'محادثة', value_type: 'bool', default_value: false, is_active: true },
  { id: 2, key: 'courses.max', name: 'Max courses', name_ar: 'أقصى دورات', value_type: 'int', default_value: 1, is_active: true },
  { id: 3, key: 'support.tier', name: 'Support', name_ar: 'دعم', value_type: 'enum', default_value: 'basic', is_active: true },
];
const pkgRow = {
  code: 'plus', name: 'Plus', name_ar: 'بلس', kind: 'plan', badge: '', sort_order: 1,
  latest_version: 2, latest_status: 'draft', active_version: 1, versions: 2,
};
const v = (version: number, status: string) => ({
  id: version, code: 'plus', version, status, name: 'Plus', name_ar: 'بلس', kind: 'plan', badge: '',
  features: [{ key: 'ai.chat', value: true }, { key: 'courses.max', value: 5 }],
  prices: [{ id: version, interval: 'monthly', amount_minor: 9900, student_amount_minor: null, valid_from: '2026-01-01T00:00:00Z' }],
});

function renderPage() {
  const qc = new QueryClient({ defaultOptions: { queries: { retry: false }, mutations: { retry: false } } });
  return render(
    <QueryClientProvider client={qc}>
      <MemoryRouter initialEntries={['/admin/packages']}>
        <Routes>
          <Route path="/admin/packages" element={<AdminPackages />} />
          <Route path="/" element={<div data-testid="home">Home</div>} />
        </Routes>
      </MemoryRouter>
    </QueryClientProvider>,
  );
}

async function openVersion(n: number) {
  fireEvent.click(await screen.findByTestId('open-plus'));
  fireEvent.click(await screen.findByTestId(`ver-${n}`));
}

const keysDeep = (o: Record<string, unknown>, p = ''): string[] =>
  Object.entries(o).flatMap(([k, val]) =>
    val && typeof val === 'object' ? keysDeep(val as Record<string, unknown>, `${p}${k}.`) : [`${p}${k}`],
  );

describe('money helpers', () => {
  it('parses pounds to whole minor units', () => {
    expect(poundsToMinor('199.50')).toBe(19950);
    expect(poundsToMinor('199.5')).toBe(19950);
    expect(poundsToMinor('0.07')).toBe(7);
    expect(poundsToMinor('100')).toBe(10000);
    expect(poundsToMinor('1.234')).toBeNull();
    expect(poundsToMinor('-1')).toBeNull();
    expect(poundsToMinor('abc')).toBeNull();
    expect(minorToPounds(19950)).toBe('199.50');
    expect(minorToPounds(7)).toBe('0.07');
  });
});

describe('AdminPackages', () => {
  beforeEach(() => {
    mockUser = { id: 3, is_staff: true, is_superuser: false };
    mockLang = 'en';
    Object.values(api).forEach((f) => (f as ReturnType<typeof vi.fn>).mockReset());
    api.packages.mockResolvedValue({ data: [pkgRow] } as never);
    api.features.mockResolvedValue({ data: defs } as never);
    api.versions.mockResolvedValue({ data: [v(2, 'draft'), v(1, 'active')] } as never);
    api.compare.mockResolvedValue({
      data: { code: 'plus', a: 1, b: 2, features: { added: [], removed: [], changed: [] }, prices: { added: [], removed: [], changed: [] } },
    } as never);
  });

  it('has the same adminPackages keys in en and ar', () => {
    const e = keysDeep((en as Record<string, Record<string, unknown>>).adminPackages).sort();
    const a = keysDeep((ar as Record<string, Record<string, unknown>>).adminPackages).sort();
    expect(a).toEqual(e);
    expect(a.length).toBeGreaterThan(30);
  });

  it('lists packages, then versions with status badges', async () => {
    renderPage();
    expect(await screen.findByTestId('pkg-plus')).toBeDefined();
    fireEvent.click(screen.getByTestId('open-plus'));
    await screen.findByTestId('ver-2');
    expect(screen.getByTestId('status-2').textContent).toBe('adminPackages.status.draft');
    expect(screen.getByTestId('status-1').textContent).toBe('adminPackages.status.active');
  });

  it('sends minor units when a draft is saved (199.50 becomes 19950)', async () => {
    api.saveMatrix.mockResolvedValue({ data: v(2, 'draft') } as never);
    api.savePrices.mockResolvedValue({ data: v(2, 'draft') } as never);
    renderPage();
    await openVersion(2);
    fireEvent.change(await screen.findByTestId('price-monthly'), { target: { value: '199.50' } });
    fireEvent.change(screen.getByTestId('student-monthly'), { target: { value: '99.9' } });
    fireEvent.change(screen.getByTestId('price-annual'), { target: { value: '1500' } });
    fireEvent.change(screen.getByTestId('cell-courses.max'), { target: { value: '10' } });
    fireEvent.click(screen.getByTestId('cell-ai.chat'));
    fireEvent.click(screen.getByTestId('save-btn'));
    await waitFor(() => expect(api.savePrices).toHaveBeenCalled());
    expect(api.saveMatrix).toHaveBeenCalledWith('plus', 2, { 'ai.chat': false, 'courses.max': 10 });
    expect(api.savePrices).toHaveBeenCalledWith('plus', 2, [
      { interval: 'monthly', amount_minor: 19950, student_amount_minor: 9990, valid_from: '2026-01-01T00:00:00Z' },
      { interval: 'annual', amount_minor: 150000, student_amount_minor: null },
    ]);
    expect(await screen.findByText('adminPackages.saved')).toBeDefined();
  });

  it('refuses a bad amount without calling the api', async () => {
    renderPage();
    await openVersion(2);
    fireEvent.change(await screen.findByTestId('price-monthly'), { target: { value: '1.999' } });
    fireEvent.click(screen.getByTestId('save-btn'));
    expect(screen.getByTestId('form-error')).toBeDefined();
    expect(api.savePrices).not.toHaveBeenCalled();
  });

  it('shows the clone hint and no edit on an active version, and clones', async () => {
    api.clone.mockResolvedValue({ data: v(3, 'draft') } as never);
    renderPage();
    await openVersion(1);
    expect(await screen.findByText('adminPackages.cloneHint')).toBeDefined();
    expect(screen.queryByTestId('save-btn')).toBeNull();
    expect((screen.getByTestId('price-monthly') as HTMLInputElement).disabled).toBe(true);
    expect((screen.getByTestId('cell-ai.chat') as HTMLInputElement).disabled).toBe(true);
    fireEvent.click(screen.getByTestId('clone-btn'));
    await waitFor(() => expect(api.clone).toHaveBeenCalledWith('plus', 1));
  });

  it('shows the 409 message inline', async () => {
    api.saveMatrix.mockResolvedValue({ data: v(2, 'draft') } as never);
    api.savePrices.mockRejectedValue({
      response: { status: 409, data: { detail: 'plus v2 is active. Only a draft can be edited.', hint: 'Clone it first.' } },
    });
    renderPage();
    await openVersion(2);
    fireEvent.change(await screen.findByTestId('price-monthly'), { target: { value: '10' } });
    fireEvent.click(screen.getByTestId('save-btn'));
    const box = await screen.findByTestId('api-error');
    expect(box.textContent).toContain('Only a draft can be edited.');
    expect(box.textContent).toContain('Clone it first.');
    expect(box.textContent).toContain('409');
  });

  it('shows a 400 field error inline', async () => {
    api.savePrices.mockRejectedValue({ response: { status: 400, data: { prices: ['Two prices have the same interval.'] } } });
    renderPage();
    await openVersion(2);
    fireEvent.change(await screen.findByTestId('price-monthly'), { target: { value: '10' } });
    fireEvent.click(screen.getByTestId('save-btn'));
    expect((await screen.findByTestId('api-error')).textContent).toContain('prices: Two prices have the same interval.');
  });

  describe('publish button', () => {
    const withRequest = (status: 'pending' | 'approved' = 'pending', requestedBy = 7) => ({
      ...v(2, 'draft'),
      publish_request: { id: 55, status, requested_by: requestedBy },
    });
    const btn = (id: string) => screen.getByTestId(id) as HTMLButtonElement;

    it('is disabled on an active version and says only a draft can be published', async () => {
      renderPage();
      await openVersion(1);
      await screen.findByTestId('publish-btn');
      expect(btn('publish-btn').disabled).toBe(true);
      expect(screen.getByTestId('publish-note').textContent).toBe('adminPackages.publishDraftOnly');
      expect(screen.queryByTestId('publish-reason')).toBeNull();
    });

    it('is enabled on a draft once a reason is typed, and sends the request', async () => {
      api.publish.mockResolvedValue({ data: { approval_id: 55, status: 'pending' } } as never);
      renderPage();
      await openVersion(2);
      await screen.findByTestId('publish-btn');
      expect(btn('publish-btn').disabled).toBe(true);
      fireEvent.change(screen.getByTestId('publish-reason'), { target: { value: 'go live' } });
      expect(btn('publish-btn').disabled).toBe(false);
      fireEvent.click(btn('publish-btn'));
      await waitFor(() => expect(api.publish).toHaveBeenCalledWith('plus', 2, 'go live'));
      expect((await screen.findByTestId('publish-notice')).textContent).toBe('adminPackages.publishSent');
    });

    it('shows awaiting approval and no decide buttons to a non-superuser', async () => {
      api.versions.mockResolvedValue({ data: [withRequest(), v(1, 'active')] } as never);
      renderPage();
      await openVersion(2);
      await screen.findByTestId('publish-btn');
      expect(btn('publish-btn').disabled).toBe(true);
      expect(btn('publish-btn').textContent).toBe('adminPackages.awaitingApproval');
      expect(screen.queryByTestId('approve-btn')).toBeNull();
      expect(screen.getByTestId('publish-note').textContent).toBe('adminPackages.decideNeedsSuper');
    });

    it('shows Approve and Reject to a superuser who did not ask, and sends the decision', async () => {
      mockUser = { id: 9, is_staff: true, is_superuser: true };
      api.versions.mockResolvedValue({ data: [withRequest(), v(1, 'active')] } as never);
      api.decide.mockResolvedValue({ data: { approval_id: 55, status: 'executed' } } as never);
      renderPage();
      await openVersion(2);
      fireEvent.click(await screen.findByTestId('approve-btn'));
      await waitFor(() => expect(api.decide).toHaveBeenCalledWith(55, true));
      expect((await screen.findByTestId('publish-notice')).textContent).toBe('adminPackages.approvedDone');
    });

    it('sends reject', async () => {
      mockUser = { id: 9, is_staff: true, is_superuser: true };
      api.versions.mockResolvedValue({ data: [withRequest(), v(1, 'active')] } as never);
      api.decide.mockResolvedValue({ data: { approval_id: 55, status: 'rejected' } } as never);
      renderPage();
      await openVersion(2);
      fireEvent.click(await screen.findByTestId('reject-btn'));
      await waitFor(() => expect(api.decide).toHaveBeenCalledWith(55, false));
    });

    it('hides Approve and Reject from the superuser who asked', async () => {
      mockUser = { id: 7, is_staff: true, is_superuser: true };
      api.versions.mockResolvedValue({ data: [withRequest('pending', 7), v(1, 'active')] } as never);
      renderPage();
      await openVersion(2);
      await screen.findByTestId('publish-btn');
      expect(screen.queryByTestId('approve-btn')).toBeNull();
      expect(screen.queryByTestId('reject-btn')).toBeNull();
      expect(screen.getByTestId('publish-note').textContent).toBe('adminPackages.selfDecide');
    });

    it('shows the 409 message when the draft changed after the request', async () => {
      mockUser = { id: 9, is_staff: true, is_superuser: true };
      api.versions.mockResolvedValue({ data: [withRequest(), v(1, 'active')] } as never);
      api.decide.mockRejectedValue({
        response: { status: 409, data: { detail: 'The draft changed after the request. Request approval again.' } },
      });
      renderPage();
      await openVersion(2);
      fireEvent.click(await screen.findByTestId('approve-btn'));
      expect(await screen.findByText(/The draft changed after the request/)).toBeDefined();
    });
  });

  it('compares two versions', async () => {
    api.compare.mockResolvedValue({
      data: {
        code: 'plus', a: 1, b: 2,
        features: { added: [], removed: [], changed: [{ key: 'courses.max', from: 3, to: 5 }] },
        prices: { added: [], removed: [], changed: [{ interval: 'monthly', from: { amount_minor: 9900, student_amount_minor: null }, to: { amount_minor: 19950, student_amount_minor: null } }] },
      },
    } as never);
    renderPage();
    fireEvent.click(await screen.findByTestId('open-plus'));
    const result = await screen.findByTestId('compare-result');
    expect(api.compare).toHaveBeenCalledWith('plus', 1, 2);
    expect(result.textContent).toContain('courses.max: 3 → 5');
    expect(result.textContent).toContain('99.00 → 199.50 EGP');
  });

  it('renders in Arabic with dir rtl and keeps numbers ltr', async () => {
    mockLang = 'ar';
    renderPage();
    const root = await screen.findByTestId('admin-packages');
    expect(root.getAttribute('dir')).toBe('rtl');
    fireEvent.click(await screen.findByTestId('open-plus'));
    fireEvent.click(await screen.findByTestId('ver-2'));
    expect((await screen.findByTestId('price-monthly')).getAttribute('dir')).toBe('ltr');
    expect(screen.getByText('بلس')).toBeDefined();
  });

  it('shows the permission message on a 403', async () => {
    api.packages.mockRejectedValue({ response: { status: 403, data: {} } });
    renderPage();
    expect((await screen.findByTestId('api-error')).textContent).toContain('adminPackages.forbidden');
  });

  it('sends a non-staff user home and makes no call', () => {
    mockUser = { is_staff: false, is_superuser: false };
    renderPage();
    expect(screen.getByTestId('home')).toBeDefined();
    expect(api.packages).not.toHaveBeenCalled();
  });
});
