import { describe, it, expect, vi } from 'vitest';
import { render, screen } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import en from '@/i18n/en.json';
import ar from '@/i18n/ar.json';
import { courseAccessLocked } from '@/lib/courseAccess';

const lang = vi.hoisted(() => ({ current: 'en' }));
vi.mock('react-i18next', () => ({
  initReactI18next: { type: '3rdParty', init: () => {} },
  useTranslation: () => ({
    t: (key: string) => {
      const dict = lang.current === 'ar' ? ar : en;
      const v = key.split('.').reduce<unknown>((o, k) => (o as Record<string, unknown>)?.[k], dict);
      return typeof v === 'string' ? v : key;
    },
    i18n: { language: lang.current },
  }),
}));

import CourseAccessLocked from './CourseAccessLocked';

const body = {
  code: 'course_access_locked' as const,
  detail_en: 'Your plan does not include this course.',
  detail_ar: 'باقتك الحالية لا تشمل هذه الدورة.',
  upsell_key: 'course.package_upgrade',
  upsell: ['pro'],
};

describe('CourseAccessLocked', () => {
  it('shows the English text and a plans link', () => {
    lang.current = 'en';
    render(<MemoryRouter><CourseAccessLocked body={body} slug="js" /></MemoryRouter>);
    expect(screen.getByText(body.detail_en)).toBeTruthy();
    expect(screen.getByRole('link', { name: 'See plans' }).getAttribute('href')).toBe('/pricing');
  });

  it('shows the Arabic text', () => {
    lang.current = 'ar';
    render(<MemoryRouter><CourseAccessLocked body={body} /></MemoryRouter>);
    expect(screen.getByText(body.detail_ar)).toBeTruthy();
  });

  it('hides the plans link when the API gives no upsell', () => {
    lang.current = 'en';
    render(<MemoryRouter><CourseAccessLocked body={{ code: 'course_access_locked' }} /></MemoryRouter>);
    expect(screen.queryByRole('link', { name: 'See plans' })).toBeNull();
  });

  it('detects only the locked 403', () => {
    expect(courseAccessLocked({ response: { status: 403, data: body } })).not.toBeNull();
    expect(courseAccessLocked({ response: { status: 403, data: { detail: 'x' } } })).toBeNull();
    expect(courseAccessLocked({ response: { status: 402, data: body } })).toBeNull();
  });
});
