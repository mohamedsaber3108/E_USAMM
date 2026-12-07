import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import { MemoryRouter, Route, Routes } from 'react-router-dom';
import en from '@/i18n/en.json';

vi.mock('react-i18next', () => ({
  initReactI18next: { type: '3rdParty', init: () => {} },
  useTranslation: () => ({
    t: (key: string, o?: Record<string, unknown>) => {
      const v = key.split('.').reduce<unknown>((x, k) => (x as Record<string, unknown>)?.[k], en);
      return typeof v === 'string' ? v.replace('{{pct}}', String(o?.pct ?? '')) : key;
    },
    i18n: { language: 'en' },
  }),
}));
vi.mock('@/components/SEO', () => ({ default: () => null }));
vi.mock('@/components/SourcesPanel', () => ({ default: () => null }));

const api = vi.hoisted(() => ({
  journeyApi: { outline: vi.fn(), next: vi.fn(), attempt: vi.fn(), card: vi.fn() },
  coursesApi: { fetchContent: vi.fn() },
}));
vi.mock('@/api', () => api);

import LearnPlayer from './LearnPlayer';

const baseOutline = {
  course: { id: 1, slug: 'js', title: 'JS' }, unlock_policy: 'sequential', mastery_threshold: 0.8, next_card_id: 11,
  modules: [{ id: 1, title: 'M', position: 1, status: 'in_progress', mastery: 0, lessons: [
    { id: 1, title: 'Variables', position: 1, status: 'in_progress', mastery: 0, locked_reason: null, cards: [] },
  ] }],
};
const quiz = { card: { id: 11, card_id: 'q1', title: 'Pick one', card_type: 'quiz', phase: null, lesson_id: 1 } };
const quizBody = {
  id: 11, card_id: 'q1', title: 'Pick one', title_ar: '', type: 'quiz', variant: '', phase: null,
  content: 'What is let?', content_ar: '', details: { options: ['A keyword', 'A fruit'] }, details_ar: {},
};
const wrong = {
  card_id: 11, is_correct: false, score: 0, feedback: 'because', attempts: 1, lesson: null, next_card_id: null,
  review_card_id: 7, next_step: { type: 'retry', target_id: 7, hint: 'Read it again.' },
  mastery_delta: { concept_id: 1, p_before: 0.5, p_after: 0.3, delta: -0.2, mastered: false, misconception: true, attempts: 2 },
};

function renderAt(path: string) {
  return render(
    <MemoryRouter initialEntries={[path]}>
      <Routes><Route path="/learn/:slug" element={<LearnPlayer />} /></Routes>
    </MemoryRouter>,
  );
}

async function answerWrong() {
  fireEvent.click(await screen.findByRole('radio', { name: 'A fruit' }));
  fireEvent.click(screen.getByRole('button', { name: en.learn.submit }));
}

beforeEach(() => {
  vi.clearAllMocks();
  api.journeyApi.outline.mockResolvedValue({ data: { ...baseOutline, mastery_ux: true, optional_card_ids: [] } });
  api.journeyApi.next.mockResolvedValue({ data: quiz });
  api.journeyApi.card.mockResolvedValue({ data: quizBody });
  api.journeyApi.attempt.mockResolvedValue({ data: wrong });
});

describe('T06 feedback panel', () => {
  it('flag on: shows the next step, mastery change and the review link', async () => {
    renderAt('/learn/js');
    await answerWrong();
    const panel = await screen.findByTestId('feedback-panel');
    expect(panel.textContent).toContain('Read it again.');
    expect(panel.textContent).toContain('went down by 20 points');
    expect(panel.textContent).toContain(en.learn.feedback.misconception);
  });

  it('flag on: a multiple-choice card has one review link, not two', async () => {
    renderAt('/learn/js');
    await answerWrong();
    await screen.findByTestId('feedback-panel');
    const links = screen.getAllByRole('link', { name: /Review the card that taught this/ });
    expect(links).toHaveLength(1);
    expect(links[0].getAttribute('href')).toBe('/learn/js?card=7');
  });

  it('flag off: no panel, the page is as before', async () => {
    api.journeyApi.outline.mockResolvedValue({ data: baseOutline });
    renderAt('/learn/js');
    await answerWrong();
    expect(await screen.findByText(en.learn.incorrect)).toBeTruthy();
    expect(screen.queryByTestId('feedback-panel')).toBeNull();
  });

  // After the main merge ?card=<id> opens inside the explore player (card must be in the outline).
  const withCard7 = {
    ...baseOutline, mastery_ux: true, optional_card_ids: [],
    modules: [{ ...baseOutline.modules[0], lessons: [{ ...baseOutline.modules[0].lessons[0], cards: [
      { id: 7, card_id: 't1', title: 'Teach it', card_type: 'knowledge', phase: null },
    ] }] }],
  };

  it('?card=7 opens the teaching card in the player with the map', async () => {
    api.journeyApi.outline.mockResolvedValue({ data: withCard7 });
    api.journeyApi.card.mockResolvedValue({ data: { ...quizBody, id: 7, title: 'Teach it', type: 'knowledge', content: 'Lesson text' } });
    renderAt('/learn/js?card=7');
    await waitFor(() => expect(api.journeyApi.card).toHaveBeenCalledWith('js', 7));
    expect((await screen.findAllByText('Teach it')).length).toBeGreaterThan(0);
  });

  it('?card=7 that the server refuses shows the locked notice', async () => {
    api.journeyApi.outline.mockResolvedValue({ data: withCard7 });
    api.journeyApi.card.mockRejectedValue({ response: { status: 423, data: { reason: null } } });
    renderAt('/learn/js?card=7');
    expect(await screen.findByRole('alert')).toBeTruthy();
    expect(screen.getByText(en.learn.lockedTitle)).toBeTruthy();
  });

  it('a bad ?card value falls back to the guided player', async () => {
    renderAt('/learn/js?card=abc');
    expect(await screen.findByText('What is let?')).toBeTruthy();
    await waitFor(() => expect(api.journeyApi.outline).toHaveBeenCalled());
  });
});

describe('T08 skip if known', () => {
  const worked = { card: { id: 12, card_id: 'k2', title: 'Worked one', card_type: 'knowledge', phase: 'worked_example', lesson_id: 1 } };
  const workedBody = { ...quizBody, id: 12, title: 'Worked one', type: 'knowledge', content: 'Step by step', details: {} };

  beforeEach(() => {
    api.journeyApi.next.mockResolvedValue({ data: worked });
    api.journeyApi.card.mockResolvedValue({ data: workedBody });
    api.journeyApi.attempt.mockResolvedValue({ data: { card_id: 12, is_correct: null, feedback: null, attempts: 1, lesson: null, next_card_id: null } });
  });

  it('flag on and concept known: shows the optional note, Skip marks the card done', async () => {
    api.journeyApi.outline.mockResolvedValue({ data: { ...baseOutline, mastery_ux: true, optional_card_ids: [12] } });
    renderAt('/learn/js');
    expect(await screen.findByText(en.learn.optional.title)).toBeTruthy();
    fireEvent.click(screen.getByRole('button', { name: en.learn.optional.skip }));
    await waitFor(() => expect(api.journeyApi.attempt).toHaveBeenCalledWith('js', 12, { answer: 'completed' }));
  });

  it('flag on but concept not known: no note', async () => {
    api.journeyApi.outline.mockResolvedValue({ data: { ...baseOutline, mastery_ux: true, optional_card_ids: [] } });
    renderAt('/learn/js');
    expect(await screen.findByText('Step by step')).toBeTruthy();
    expect(screen.queryByText(en.learn.optional.title)).toBeNull();
  });

  it('flag off: no note even if ids are listed', async () => {
    api.journeyApi.outline.mockResolvedValue({ data: { ...baseOutline, mastery_ux: false, optional_card_ids: [12] } });
    renderAt('/learn/js');
    expect(await screen.findByText('Step by step')).toBeTruthy();
    expect(screen.queryByText(en.learn.optional.title)).toBeNull();
  });
});

describe('T07 confidence taps', () => {
  const sure = () => screen.getByRole('button', { name: en.learn.confidence.c4 });

  it('flag on: taps show after an answer is chosen and the number is sent', async () => {
    renderAt('/learn/js');
    expect(screen.queryByRole('button', { name: en.learn.confidence.c4 })).toBeNull();
    fireEvent.click(await screen.findByRole('radio', { name: 'A fruit' }));
    fireEvent.click(sure());
    fireEvent.click(screen.getByRole('button', { name: en.learn.submit }));
    await waitFor(() => expect(api.journeyApi.attempt).toHaveBeenCalledWith('js', 11, { answer: 1, confidence: 4 }));
  });

  it('flag on: no tap needed, submit sends no confidence', async () => {
    renderAt('/learn/js');
    await answerWrong();
    await waitFor(() => expect(api.journeyApi.attempt).toHaveBeenCalledWith('js', 11, { answer: 1 }));
  });

  it('a second tap on the same level clears it', async () => {
    renderAt('/learn/js');
    fireEvent.click(await screen.findByRole('radio', { name: 'A fruit' }));
    fireEvent.click(sure());
    fireEvent.click(sure());
    fireEvent.click(screen.getByRole('button', { name: en.learn.submit }));
    await waitFor(() => expect(api.journeyApi.attempt).toHaveBeenCalledWith('js', 11, { answer: 1 }));
  });

  it('flag off: no taps and no confidence sent', async () => {
    api.journeyApi.outline.mockResolvedValue({ data: baseOutline });
    renderAt('/learn/js');
    fireEvent.click(await screen.findByRole('radio', { name: 'A fruit' }));
    expect(screen.queryByRole('button', { name: en.learn.confidence.c4 })).toBeNull();
    fireEvent.click(screen.getByRole('button', { name: en.learn.submit }));
    await waitFor(() => expect(api.journeyApi.attempt).toHaveBeenCalledWith('js', 11, { answer: 1 }));
  });
});
