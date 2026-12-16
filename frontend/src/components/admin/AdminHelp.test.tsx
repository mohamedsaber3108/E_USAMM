import { describe, it, expect, beforeEach } from 'vitest';
import { render, screen } from '@testing-library/react';
import { I18nextProvider } from 'react-i18next';
import i18n from '@/i18n';
import en from '@/i18n/modules/__fixtures__/sample.en.json';
import ar from '@/i18n/modules/__fixtures__/sample.ar.json';
import { AdminHelp, FieldHelp } from './AdminShared';

i18n.addResourceBundle('en', 'translation', en, true, false);
i18n.addResourceBundle('ar', 'translation', ar, true, false);

function ui() {
  return (
    <I18nextProvider i18n={i18n}>
      <div dir={i18n.language === 'ar' ? 'rtl' : 'ltr'} data-testid="root">
        <AdminHelp helpKey="sampleHelp.page" />
        <FieldHelp helpKey="sampleHelp.field" />
      </div>
    </I18nextProvider>
  );
}

beforeEach(async () => {
  await i18n.changeLanguage('en');
});

describe('AdminHelp and FieldHelp', () => {
  it('render English text', async () => {
    await i18n.changeLanguage('en');
    render(ui());
    expect(screen.getByTestId('admin-help').textContent).toBe('Sample page help.');
    expect(screen.getByTestId('field-help').textContent).toBe('Sample field help.');
    expect(screen.getByTestId('root').getAttribute('dir')).toBe('ltr');
  });

  it('render Arabic text with RTL', async () => {
    await i18n.changeLanguage('ar');
    render(ui());
    expect(screen.getByTestId('admin-help').textContent).toContain('شرح الصفحة');
    expect(screen.getByTestId('field-help').textContent).toContain('شرح الحقل');
    expect(screen.getByTestId('root').getAttribute('dir')).toBe('rtl');
    expect(document.documentElement.dir).toBe('rtl');
  });

  it('render nothing, not a raw key, when the key is missing', () => {
    const { container } = render(
      <I18nextProvider i18n={i18n}>
        <AdminHelp helpKey="sampleHelp.nope" />
        <AdminHelp route="/admin/not-registered" />
        <FieldHelp helpKey="adminHelp.missing.field" />
      </I18nextProvider>,
    );
    expect(container.innerHTML).toBe('');
    expect(screen.queryByText(/adminHelp|sampleHelp/)).toBeNull();
  });
});
