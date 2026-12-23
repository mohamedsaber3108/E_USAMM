import { describe, it, expect } from 'vitest';
import { errorMessage } from './shared';

describe('errorMessage', () => {
  it('403 without server text uses the caller fallback, never a built-in English line', () => {
    expect(errorMessage({ response: { status: 403, data: {} } }, 'نص بديل')).toBe('نص بديل');
  });
  it('403 with server text shows it', () => {
    expect(errorMessage({ response: { status: 403, data: { detail: 'No.' } } }, 'x')).toBe('No.');
  });
});
