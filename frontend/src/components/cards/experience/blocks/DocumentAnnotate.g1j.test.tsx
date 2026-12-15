import { describe, it, expect, vi } from 'vitest';
import { render, screen, fireEvent } from '@testing-library/react';
import { DocumentAnnotate } from './InteractiveBlocks';
import { describeG1aCommon } from './g1aCommon';
import { alt, p, props } from './g1aTestKit';

vi.mock('react-i18next', async () => (await import('./g1aTestKit')).i18nMock);

const data = {
  document: p('Pay within 30 days of the invoice', 'ادفع خلال 30 يوما من الفاتورة'),
  notes: [
    { mark: p('30 days', '30 يوما'), text: p('Short deadline', 'موعد قصير') },
    { mark: p('invoice', 'الفاتورة'), text: p('The date on it counts', 'يحسب من تاريخها') },
  ],
};

describeG1aCommon('document_annotate', DocumentAnnotate, data);

describe('document_annotate behaviour', () => {
  it('opens a note, marks its phrase, and closes it on a second click', () => {
    render(<DocumentAnnotate {...props('document_annotate', { ...data, ...alt })} />);
    expect(screen.queryByTestId('document-mark')).toBeNull();
    fireEvent.click(screen.getByTestId('note-btn-0'));
    expect(screen.getByTestId('document-mark').textContent).toBe('30 days');
    expect(screen.getByTestId('note-text').textContent).toBe('Short deadline');
    expect(screen.getByTestId('note-btn-0').getAttribute('aria-pressed')).toBe('true');
    fireEvent.click(screen.getByTestId('note-btn-1'));
    expect(screen.getByTestId('document-mark').textContent).toBe('invoice');
    fireEvent.click(screen.getByTestId('note-btn-1'));
    expect(screen.queryByTestId('note-text')).toBeNull();
  });

  it('keyboard path: note buttons are native, take focus, and work in Arabic', () => {
    render(<DocumentAnnotate {...props('document_annotate', { ...data, ...alt }, 'ar')} />);
    const btn = screen.getByTestId('note-btn-0');
    expect(btn.tagName).toBe('BUTTON');
    btn.focus();
    expect(document.activeElement).toBe(btn);
    fireEvent.click(btn);
    expect(screen.getByTestId('document-mark').textContent).toBe('30 يوما');
    expect(screen.getByTestId('note-text').textContent).toBe('موعد قصير');
    expect(screen.getByRole('list').getAttribute('aria-label')).toBe('ملاحظات على الوثيقة');
  });

  it('a phrase that is not in the text marks nothing and does not crash', () => {
    const odd = { ...data, notes: [{ mark: p('absent', 'غائب'), text: p('Note', 'ملاحظة') }] };
    render(<DocumentAnnotate {...props('document_annotate', { ...odd, ...alt })} />);
    fireEvent.click(screen.getByTestId('note-btn-0'));
    expect(screen.queryByTestId('document-mark')).toBeNull();
    expect(screen.getByTestId('note-text').textContent).toBe('Note');
  });

  it('has no motion of its own in reduced motion', () => {
    const { container } = render(<DocumentAnnotate {...props('document_annotate', { ...data, ...alt }, 'en', 0, true)} />);
    expect(container.innerHTML).not.toContain('transition');
  });
});
