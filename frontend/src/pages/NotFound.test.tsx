import { describe, it, expect, vi, afterEach } from 'vitest';
import { render } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { HelmetProvider } from 'react-helmet-async';
import NotFound, { NOT_FOUND_CLASSES } from './NotFound';

vi.mock('react-i18next', () => ({ useTranslation: () => ({ t: (k: string) => k }) }));

const renderPage = () =>
  render(
    <HelmetProvider>
      <MemoryRouter initialEntries={['/nope']}>
        <NotFound />
      </MemoryRouter>
    </HelmetProvider>,
  );

afterEach(() => {
  vi.unstubAllEnvs();
  vi.restoreAllMocks();
});

describe('NotFound WT-03', () => {
  it('flag off (default): keeps the old light gradient', () => {
    vi.spyOn(console, 'error').mockImplementation(() => {});
    const { container } = renderPage();
    expect((container.firstChild as HTMLElement).className).toContain('from-teal-50');
  });

  it('flag on: page uses background and foreground tokens', () => {
    vi.spyOn(console, 'error').mockImplementation(() => {});
    vi.stubEnv('VITE_WT_DARK_404_ENABLED', 'true');
    const { container, getByText } = renderPage();
    const root = container.firstChild as HTMLElement;
    expect(root.className).toContain('bg-background');
    expect(root.className).toContain('text-foreground');
    expect(getByText('notFound.title').className).toContain('text-foreground');
    expect(getByText('notFound.description').className).toContain('text-foreground');
  });

  it('flag on: no hard-coded light palette class remains', () => {
    const all = Object.values(NOT_FOUND_CLASSES.dark404).join(' ');
    expect(all).not.toMatch(/from-teal-50|to-gray-100|bg-gradient|text-gray-/);
    // the only light pair left is the outline hover, and it has a dark override
    expect(all).toContain('dark:hover:bg-teal-900/40');
    expect(all).toContain('dark:text-teal-300');
  });
});
