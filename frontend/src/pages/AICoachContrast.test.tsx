import { describe, it, expect, vi } from 'vitest';
import { render } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { readFileSync } from 'node:fs';
import { resolve } from 'node:path';
import { MessageBubble } from './AICoach';
vi.mock('@/contexts/AuthContext', () => ({
  useAuth: () => ({ isAuthenticated: true, isLoading: false, user: { id: 1, email: 'l@example.com' } }),
}));


vi.mock('react-i18next', () => ({
  useTranslation: () => ({ t: (key: string) => key, i18n: { language: 'en' } }),
}));
vi.mock('@/components/SEO', () => ({ default: () => null }));
vi.mock('@/api', () => ({
  aiCoachApi: { chat: vi.fn(), suggestionClick: vi.fn() },
  coursesApi: { enroll: vi.fn() },
  bundlesApi: { enroll: vi.fn() },
}));

function bubble(role: 'user' | 'assistant') {
  return render(
    <MemoryRouter>
      <MessageBubble
        message={{ role, content: 'Hello', timestamp: new Date().toISOString() } as never}
        onCopy={() => {}}
        copyLabel="copy"
        suggestedLabel="s"
        enrolLabel="e"
      />
    </MemoryRouter>
  );
}

describe('AICoach contrast', () => {
  it('user bubble and avatar use fixed dark gradients with white text (not theme-dependent primary)', () => {
    const { container } = bubble('user');
    const html = container.innerHTML;
    expect(html).toContain('from-blue-700 to-teal-800');
    expect(html).not.toContain('from-info');
    expect(html).not.toContain('to-primary');
    expect(container.querySelectorAll('.text-white').length).toBeGreaterThan(0);
  });

  it('assistant avatar gradient is dark enough for the white icon', () => {
    const { container } = bubble('assistant');
    expect(container.innerHTML).toContain('from-teal-700 to-teal-800');
    expect(container.innerHTML).not.toContain('to-teal-600');
  });

  it('page hint and counter use the muted-foreground token, not gray-400 or 60% alpha', () => {
    const src = readFileSync(resolve(__dirname, './AICoach.tsx'), 'utf8');
    expect(src).not.toContain('text-gray-400');
    expect(src).not.toContain('text-muted-foreground/60');
  });
});
