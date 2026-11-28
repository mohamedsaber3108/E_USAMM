import { describe, it, expect } from 'vitest';
import html from '../index.html?raw';
import css from './index.css?raw';

describe('self-hosted fonts (FE-07)', () => {
  it.each([['index.html', html], ['index.css', css]])('%s has no Google Fonts host', (_n, text) => {
    expect(text).not.toContain('fonts.googleapis.com');
    expect(text).not.toContain('fonts.gstatic.com');
  });

  it('uses one Arabic family (no Cairo mix)', () => {
    expect(css).not.toContain("'Cairo'");
  });
});
