import { describe, it, expect, vi } from 'vitest';
import { render, screen, fireEvent } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { MessageBubble } from './AICoach';
vi.mock('@/contexts/AuthContext', () => ({
  useAuth: () => ({ isAuthenticated: true, isLoading: false, user: { id: 1, email: 'l@example.com' } }),
}));


const enroll = vi.fn();
const click = vi.fn((..._args: unknown[]) => Promise.resolve());

vi.mock('react-i18next', () => ({
  useTranslation: () => ({
    t: (key: string) => key,
    i18n: { language: 'en' },
  }),
}));

vi.mock('@/components/SEO', () => ({
  default: () => null,
}));

vi.mock('@/api', () => ({
  aiCoachApi: { chat: vi.fn(), suggestionClick: (...a: unknown[]) => click(...a) },
  coursesApi: { enroll: (...a: unknown[]) => enroll(...a) },
  bundlesApi: { enroll: (...a: unknown[]) => enroll(...a) },
}));

describe('AICoach suggestion card', () => {
  it('links to the course page, names the course, and never enrols', () => {
    render(
      <MemoryRouter>
        <MessageBubble
          message={{
            role: 'assistant',
            content: 'Try this',
            timestamp: new Date().toISOString(),
            suggested_courses: [{ slug: 'python-basics', title: 'Python Basics', reason: 'fits you' }],
          } as never}
          onCopy={() => {}}
          copyLabel="copy"
          suggestedLabel="Suggested courses"
          enrolLabel="View course"
        />
      </MemoryRouter>
    );
    const link = screen.getByRole('link', { name: /Python Basics/ });
    expect(link.getAttribute('href')).toBe('/courses/python-basics');
    expect(link.getAttribute('aria-label')).toBe('View course: Python Basics');
    expect(screen.getByRole('region', { name: 'Suggested courses' })).toBeDefined();
    fireEvent.click(link);
    expect(click).toHaveBeenCalledWith('python-basics');
    expect(enroll).not.toHaveBeenCalled();
  });
});
