import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import { MemoryRouter, Route, Routes } from 'react-router-dom';
import en from '@/i18n/en.json';

vi.mock('react-i18next', () => ({
  initReactI18next: { type: '3rdParty', init: () => {} },
  useTranslation: () => ({
    t: (key: string, vars?: Record<string, unknown>) => {
      const v = key.split('.').reduce<unknown>((o, k) => (o as Record<string, unknown>)?.[k], en);
      if (typeof v !== 'string') return key;
      return v.replace(/\{\{(\w+)\}\}/g, (_, k) => String(vars?.[k] ?? ''));
    },
    i18n: { language: 'en' },
  }),
}));
vi.mock('@/components/SEO', () => ({ default: () => null }));

const api = vi.hoisted(() => ({
  journeyApi: { masteryStatus: vi.fn(), masteryStart: vi.fn(), masterySubmit: vi.fn(), card: vi.fn(), attempt: vi.fn() },
}));
vi.mock('@/api', () => api);

import MasteryCheck from './MasteryCheck';

const item = (id: number, scenario = false) => ({
  id, card_id: `q${id}`, title: `Question ${id}`, title_ar: '', type: 'quiz', variant: '', phase: null,
  content: `Body ${id}`, content_ar: '', details: { options: [`Wrong ${id}`, `Right ${id}`] }, details_ar: {},
  is_scenario: scenario,
});
const summary = { check_id: 5, module_id: 7, threshold: 0.8, passed: false, remediation: null };

function renderPage() {
  return render(
    <MemoryRouter initialEntries={['/learn/js/check/7']}>
      <Routes><Route path="/learn/:slug/check/:moduleId" element={<MasteryCheck />} /></Routes>
    </MemoryRouter>,
  );
}

beforeEach(() => {
  vi.clearAllMocks();
  api.journeyApi.masteryStatus.mockResolvedValue({ data: { module_id: 7, threshold: 0.8, attempts: 0, passed: false, open_check_id: null, last: null } });
});

describe('MasteryCheck page', () => {
  it('shows not-available when the server answers 404', async () => {
    api.journeyApi.masteryStatus.mockRejectedValue({ response: { status: 404 } });
    renderPage();
    expect(await screen.findByText(en.masteryCheck.notAvailable)).toBeTruthy();
  });

  it('shows the need-more-questions message on a 409', async () => {
    api.journeyApi.masteryStart.mockRejectedValue({ response: { status: 409, data: { code: 'not_enough_items' } } });
    renderPage();
    fireEvent.click(await screen.findByRole('button', { name: en.masteryCheck.start }));
    expect(await screen.findByText(en.masteryCheck.notEnoughItems)).toBeTruthy();
  });

  it('runs a check: start, answer all, submit by card id, show the fail plan', async () => {
    api.journeyApi.masteryStart.mockResolvedValue({ data: { ...summary, status: 'open', attempt_no: 1, score: null, items: [item(1, true), item(2)] } });
    api.journeyApi.masterySubmit.mockResolvedValue({
      data: {
        ...summary, status: 'failed', score: 0.5,
        items: [{ card_id: 1, correct: true, score: 1, explanation: null }, { card_id: 2, correct: false, score: 0, explanation: null }],
        remediation: {
          weakest: { type: 'concept', id: 3 },
          explanation: { id: 90, title: 'Other view', title_ar: '', type: 'knowledge' },
          worked_example: null,
          variants: [{ id: 91, title: 'New variant', title_ar: '', type: 'quiz' }],
        },
      },
    });
    renderPage();
    fireEvent.click(await screen.findByRole('button', { name: en.masteryCheck.start }));
    expect(await screen.findByText('Question 1')).toBeTruthy();
    expect(screen.getByText(en.masteryCheck.scenario)).toBeTruthy();
    const send = screen.getByRole('button', { name: en.masteryCheck.submit }) as HTMLButtonElement;
    expect(send.disabled).toBe(true);
    fireEvent.click(screen.getByText('Right 1'));
    fireEvent.click(screen.getByText('Wrong 2'));
    await waitFor(() => expect((screen.getByRole('button', { name: en.masteryCheck.submit }) as HTMLButtonElement).disabled).toBe(false));
    fireEvent.click(screen.getByRole('button', { name: en.masteryCheck.submit }));
    await waitFor(() => expect(api.journeyApi.masterySubmit).toHaveBeenCalledWith('js', 7, 5, { '1': 1, '2': 0 }));
    expect(await screen.findByText(en.masteryCheck.failedTitle)).toBeTruthy();
    expect(screen.getByText(en.masteryCheck.remediationTitle)).toBeTruthy();
    expect(screen.getByText(/Other view/)).toBeTruthy();
    expect(screen.getByText(/New variant/)).toBeTruthy();
    expect(screen.getByRole('button', { name: en.masteryCheck.tryAgain })).toBeTruthy();
  });

  it('shows a pass with no plan and no retry button', async () => {
    api.journeyApi.masteryStart.mockResolvedValue({ data: { ...summary, status: 'open', attempt_no: 1, score: null, items: [item(1, true)] } });
    api.journeyApi.masterySubmit.mockResolvedValue({
      data: { ...summary, status: 'passed', passed: true, score: 1, items: [{ card_id: 1, correct: true, score: 1, explanation: null }] },
    });
    renderPage();
    fireEvent.click(await screen.findByRole('button', { name: en.masteryCheck.start }));
    fireEvent.click(await screen.findByText('Right 1'));
    fireEvent.click(screen.getByRole('button', { name: en.masteryCheck.submit }));
    expect(await screen.findByText(en.masteryCheck.passedTitle)).toBeTruthy();
    expect(screen.queryByText(en.masteryCheck.remediationTitle)).toBeNull();
    expect(screen.queryByRole('button', { name: en.masteryCheck.tryAgain })).toBeNull();
  });
});
