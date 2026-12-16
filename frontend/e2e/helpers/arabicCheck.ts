import { expect, type Page } from '@playwright/test';
import { open } from '../fixtures';

/** A raw i18n key looks like admin.users.title: lower-case dotted words, no spaces. */
export const RAW_KEY = /\b[a-z][a-zA-Z0-9]*(?:\.[a-zA-Z0-9_-]+){1,}\b/;

/**
 * The 8th wire: every admin page PR calls this for its route (page already logged in as admin).
 * Checks: html dir is rtl, no raw key is visible, and no English default is left in the body text
 * (a run of 3 or more Latin words that is not inside a <bdi>, code, pre or input).
 * Allowed Latin text: pass `allow` regexes for product names.
 */
export async function expectArabicPage(page: Page, path: string, allow: RegExp[] = []) {
  await open(page, path, 'ar');
  await expect(page.locator('html')).toHaveAttribute('dir', 'rtl');
  await expect(page.locator('html')).toHaveAttribute('lang', 'ar');
  await page.waitForLoadState('networkidle');

  const texts = await page.evaluate(() => {
    const out: string[] = [];
    const w = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
    for (let n = w.nextNode(); n; n = w.nextNode()) {
      const el = n.parentElement;
      if (!el || el.closest('bdi,code,pre,script,style,noscript,input,textarea')) continue;
      const s = (n.textContent || '').trim();
      if (s) out.push(s);
    }
    return out;
  });

  const rawKeys = texts.filter((s) => RAW_KEY.test(s) && !/\s/.test(s) && !/\.(com|org|net|io)\b/.test(s));
  expect(rawKeys, `raw i18n keys on ${path}`).toEqual([]);

  const english = texts.filter(
    (s) => /^[A-Za-z][A-Za-z ,.'-]*$/.test(s) && s.split(/\s+/).length >= 3 && !allow.some((r) => r.test(s)),
  );
  expect(english, `English text on ${path}`).toEqual([]);
}
