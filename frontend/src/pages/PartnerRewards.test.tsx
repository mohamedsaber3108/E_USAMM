import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen, waitFor, fireEvent } from '@testing-library/react';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { MemoryRouter } from 'react-router-dom';
import en from '@/i18n/modules/partner-rewards.en.json';
import ar from '@/i18n/modules/partner-rewards.ar.json';
import client from '@/api/client';
import PartnerRewards from './PartnerRewards';
import AdminPartnerRewards from './AdminPartnerRewards';
import PartnerRewardsLink from '@/components/PartnerRewardsLink';

let lang = 'en';
vi.mock('react-i18next', () => ({
  initReactI18next: { type: '3rdParty', init: () => {} },
  useTranslation: () => ({
    t: (key: string, opts?: { date?: string; defaultValue?: string }) => {
      const v = key.split('.').reduce<unknown>((o, k) => (o as Record<string, unknown>)?.[k], lang === 'ar' ? ar : en);
      if (typeof v !== 'string') return opts?.defaultValue ?? key;
      return opts?.date ? v.replace('{{date}}', opts.date) : v;
    },
    i18n: { language: lang },
  }),
}));
vi.mock('@/api/client', () => ({ default: { get: vi.fn(), post: vi.fn() } }));
vi.mock('@/components/SEO', () => ({ default: () => null }));
vi.mock('@/components/admin/AdminShared', () => ({
  useAdminGuard: () => ({ user: { is_staff: true }, isLoading: false, isAdmin: true }),
  AdminPageHeader: ({ title }: { title: string }) => <h1>{title}</h1>,
  AdminLoadingSkeleton: () => <div>loading</div>,
}));

const qc = () => new QueryClient({ defaultOptions: { queries: { retry: false } } });
const wrap = (ui: React.ReactNode) =>
  render(
    <QueryClientProvider client={qc()}>
      <MemoryRouter>{ui}</MemoryRouter>
    </QueryClientProvider>,
  );

const reward = (over = {}) => ({
  id: 1, partner: 'cilantro', status: 'pending', qualifier_type: 'course_completed', qualifier_id: 7,
  milestone_met: true, expires_at: null, claimed_at: null, voucher_code: '', ...over,
});

beforeEach(() => {
  lang = 'en';
  vi.mocked(client.get).mockReset();
  vi.mocked(client.post).mockReset();
});

describe('PartnerRewards (learner)', () => {
  it('claims a ready reward and posts to the claim route', async () => {
    vi.mocked(client.get).mockResolvedValue({ data: { results: [reward()] } });
    vi.mocked(client.post).mockResolvedValue({ data: reward({ status: 'claimed', voucher_code: 'CIL-1' }) });
    wrap(<PartnerRewards />);
    fireEvent.click(await screen.findByText(en.partnerRewards.claim));
    await waitFor(() => expect(client.post).toHaveBeenCalledWith('/payments/partner-rewards/1/claim/'));
    expect(await screen.findByText(en.partnerRewards.claimed)).toBeInTheDocument();
  });

  it('disables the claim button and shows the goal before the milestone', async () => {
    vi.mocked(client.get).mockResolvedValue({ data: { results: [reward({ milestone_met: false })] } });
    wrap(<PartnerRewards />);
    expect(await screen.findByText(en.partnerRewards.goal.course_completed)).toBeInTheDocument();
    expect(screen.getByText(en.partnerRewards.claim)).toBeDisabled();
  });

  it('shows the own code of a claimed reward', async () => {
    vi.mocked(client.get).mockResolvedValue({ data: { results: [reward({ status: 'claimed', voucher_code: 'CIL-9', claimed_at: '2026-12-01T10:00:00Z' })] } });
    wrap(<PartnerRewards />);
    expect(await screen.findByText('CIL-9')).toBeInTheDocument();
    expect(screen.queryByText(en.partnerRewards.claim)).toBeNull();
  });

  it('shows the server refusal text', async () => {
    vi.mocked(client.get).mockResolvedValue({ data: { results: [reward()] } });
    vi.mocked(client.post).mockRejectedValue({ response: { status: 409, data: { code: 'limit_reached' } } });
    wrap(<PartnerRewards />);
    fireEvent.click(await screen.findByText(en.partnerRewards.claim));
    expect(await screen.findByText(en.partnerRewards.errors.limit_reached)).toBeInTheDocument();
  });

  it('renders in Arabic', async () => {
    lang = 'ar';
    vi.mocked(client.get).mockResolvedValue({ data: { results: [reward({ milestone_met: false })] } });
    wrap(<PartnerRewards />);
    expect(await screen.findByText(ar.partnerRewards.title)).toBeInTheDocument();
    expect(screen.getByText(ar.partnerRewards.partners.cilantro)).toBeInTheDocument();
    expect(screen.getByText(ar.partnerRewards.goal.course_completed)).toBeInTheDocument();
  });

  it('shows the plain notice in Arabic while the flag is off (404)', async () => {
    lang = 'ar';
    vi.mocked(client.get).mockRejectedValue({ response: { status: 404 } });
    wrap(<PartnerRewards />);
    expect(await screen.findByText(ar.partnerRewards.unavailableTitle)).toBeInTheDocument();
  });
});

describe('PartnerRewardsLink', () => {
  it('shows the link only when the server answers', async () => {
    vi.mocked(client.get).mockResolvedValue({ data: { results: [] } });
    wrap(<PartnerRewardsLink />);
    expect(await screen.findByText(en.partnerRewards.linkLabel)).toHaveAttribute('href', '/rewards');
  });

  it('hides the link while the flag is off', async () => {
    vi.mocked(client.get).mockRejectedValue({ response: { status: 404 } });
    wrap(<PartnerRewardsLink />);
    await waitFor(() => expect(client.get).toHaveBeenCalled());
    expect(screen.queryByText(en.partnerRewards.linkLabel)).toBeNull();
  });
});

describe('AdminPartnerRewards', () => {
  const claim = { id: 3, user_id: 2, user_email: 'a@test.com', partner: 'cilantro', voucher_code: 'CIL-3', qualifier_type: 'course_completed', qualifier_id: 7, claimed_at: '2026-12-01T10:00:00Z' };

  it('lists claims and filters through the server', async () => {
    vi.mocked(client.get).mockResolvedValue({ data: { results: [claim] } });
    wrap(<AdminPartnerRewards />);
    expect(await screen.findByText('CIL-3')).toBeInTheDocument();
    fireEvent.change(screen.getByLabelText(en.adminPartnerRewards.filters.user), { target: { value: 'a@test' } });
    fireEvent.click(screen.getByText(en.adminPartnerRewards.filters.apply));
    await waitFor(() =>
      expect(client.get).toHaveBeenCalledWith('/payments/admin/partner-rewards/claims/', { params: { user: 'a@test' } }),
    );
  });

  it('staff loads codes and offers a reward', async () => {
    vi.mocked(client.get).mockImplementation(async (url: string) => ({
      data: { results: url.includes('/codes/') ? [{ partner: 'cilantro', free: 4, used: 1 }] : url.includes('/offers/') ? [] : [claim] },
    }));
    vi.mocked(client.post).mockResolvedValue({ data: { added: 2, skipped: 1 } });
    wrap(<AdminPartnerRewards />);
    const m = en.adminPartnerRewards.manage;
    fireEvent.change(await screen.findByLabelText(m.codes.label), { target: { value: 'A1\nA2\nA1' } });
    fireEvent.click(screen.getByText(m.codes.submit));
    await waitFor(() =>
      expect(client.post).toHaveBeenCalledWith('/payments/admin/partner-rewards/codes/', { partner: 'cilantro', codes: ['A1', 'A2', 'A1'] }),
    );
    expect(await screen.findByText(/Added:/)).toBeInTheDocument();

    vi.mocked(client.post).mockClear();
    vi.mocked(client.post).mockResolvedValue({ data: {} });
    fireEvent.change(screen.getByLabelText(m.offer.user), { target: { value: 'a@test.com' } });
    fireEvent.change(screen.getByLabelText(m.offer.course), { target: { value: '7' } });
    fireEvent.click(screen.getByText(m.offer.submit));
    await waitFor(() =>
      expect(client.post).toHaveBeenCalledWith('/payments/admin/partner-rewards/offers/', {
        user: 'a@test.com', partner: 'cilantro', qualifier_type: 'course_completed', qualifier_id: 7,
      }),
    );
  });

  it('renders in Arabic', async () => {
    lang = 'ar';
    vi.mocked(client.get).mockResolvedValue({ data: { results: [claim] } });
    wrap(<AdminPartnerRewards />);
    expect(await screen.findByText(ar.adminPartnerRewards.title)).toBeInTheDocument();
    expect(await screen.findByText(ar.adminPartnerRewards.columns.code)).toBeInTheDocument();
  });

  it('shows the notice while the flag is off (404)', async () => {
    vi.mocked(client.get).mockRejectedValue({ response: { status: 404 } });
    wrap(<AdminPartnerRewards />);
    expect(await screen.findByText(en.adminPartnerRewards.unavailableTitle)).toBeInTheDocument();
  });
});
