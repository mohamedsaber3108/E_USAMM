/**
 * Tests for InkPlayer component
 *
 * inkjs v2.2.0 is MIT licensed - suitable for commercial use.
 */
import { render, screen, waitFor } from '@testing-library/react';
import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest';
import { InkPlayer } from './InkPlayer';

// Mock fetch for story JSON
const mockFetch = vi.fn();
global.fetch = mockFetch;

describe('InkPlayer', () => {
  beforeEach(() => {
    mockFetch.mockReset();
  });

  afterEach(() => {
    vi.clearAllMocks();
  });

  it('shows loading state initially', () => {
    mockFetch.mockImplementation(() => new Promise(() => {})); // Never resolves

    render(<InkPlayer storyUrl="/test-story.json" />);
    expect(screen.getByTestId('ink-player-loading')).toBeInTheDocument();
  });

  it('displays error on fetch failure', async () => {
    mockFetch.mockRejectedValueOnce(new Error('Network error'));

    render(<InkPlayer storyUrl="/missing-story.json" />);

    await waitFor(() => {
      expect(screen.getByTestId('ink-player-error')).toBeInTheDocument();
    });

    expect(screen.getByText(/Network error/)).toBeInTheDocument();
  });

  it('displays error on HTTP error', async () => {
    mockFetch.mockResolvedValueOnce({
      ok: false,
      status: 404,
    });

    render(<InkPlayer storyUrl="/not-found.json" />);

    await waitFor(() => {
      expect(screen.getByTestId('ink-player-error')).toBeInTheDocument();
    });

    expect(screen.getByText(/404/)).toBeInTheDocument();
  });

  it('handles invalid story JSON gracefully', async () => {
    // Invalid JSON structure - inkjs will fail to parse
    mockFetch.mockResolvedValueOnce({
      ok: true,
      json: () => Promise.resolve({ invalid: 'structure' }),
    });

    render(<InkPlayer storyUrl="/invalid-story.json" />);

    await waitFor(() => {
      expect(screen.getByTestId('ink-player-error')).toBeInTheDocument();
    });
  });

  it('applies custom className to loading state', () => {
    mockFetch.mockImplementation(() => new Promise(() => {})); // Never resolves

    render(<InkPlayer storyUrl="/test.json" className="custom-class" />);
    
    const loadingEl = screen.getByTestId('ink-player-loading');
    expect(loadingEl).toHaveClass('custom-class');
  });

  it('applies custom className to error state', async () => {
    mockFetch.mockRejectedValueOnce(new Error('Test error'));

    render(<InkPlayer storyUrl="/test.json" className="custom-class" />);

    await waitFor(() => {
      const errorEl = screen.getByTestId('ink-player-error');
      expect(errorEl).toHaveClass('custom-class');
    });
  });
});
