import { describe, it, expect } from 'vitest';
import html from '../index.html?raw';
import css from './index.css?raw';
import tw from '../tailwind.config.ts?raw';
import nginx from '../../deploy/nginx-eusam.conf?raw';

describe('self-hosted fonts (FE-07)', () => {
  it.each([['index.html', html], ['index.css', css], ['tailwind.config.ts', tw], ['deploy/nginx-eusam.conf', nginx]])('%s has no Google Fonts host', (_n, text) => {
    expect(text).not.toContain('fonts.googleapis.com');
    expect(text).not.toContain('fonts.gstatic.com');
  });

  it('uses one Arabic family and no old Latin family', () => {
    for (const text of [css, tw]) {
      expect(text).not.toMatch(/Cairo/);
      expect(text).not.toMatch(/Poppins/);
    }
  });

  it('body and heading families fall back to Plex Arabic for Arabic letters', () => {
    expect(tw).toMatch(/body: \['"IBM Plex Sans"', '"IBM Plex Sans Arabic"'/);
    expect(tw).toMatch(/heading: \['"IBM Plex Sans"', '"IBM Plex Sans Arabic"'/);
  });
});
