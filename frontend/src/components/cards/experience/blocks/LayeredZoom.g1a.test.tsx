import { describe, it, expect, vi } from 'vitest';
import { render, screen, fireEvent } from '@testing-library/react';
import { LayeredZoom } from './InteractiveBlocks';
import { describeG1aCommon } from './g1aCommon';
import { alt, p, props } from './g1aTestKit';

vi.mock('react-i18next', async () => (await import('./g1aTestKit')).i18nMock);

const data = {
  levels: [
    { title: p('Company', 'الشركة'), text: p('Whole company', 'الشركة كلها') },
    { title: p('Team', 'الفريق'), text: p('One team', 'فريق واحد') },
    { title: p('Person', 'الفرد'), text: p('One person', 'شخص واحد') },
  ],
};

describeG1aCommon('layered_zoom', LayeredZoom, data);

describe('layered_zoom behaviour', () => {
  it('starts at the beat level and zooms with the buttons', () => {
    render(<LayeredZoom {...props('layered_zoom', { ...data, ...alt }, 'en', 1)} />);
    expect(screen.getByTestId('zoom-text').textContent).toBe('One team');
    fireEvent.click(screen.getByTestId('zoom-in'));
    expect(screen.getByTestId('zoom-text').textContent).toBe('One person');
    expect((screen.getByTestId('zoom-in') as HTMLButtonElement).disabled).toBe(true);
    fireEvent.click(screen.getByTestId('zoom-out'));
    fireEvent.click(screen.getByTestId('zoom-out'));
    expect(screen.getByTestId('zoom-text').textContent).toBe('Whole company');
    expect((screen.getByTestId('zoom-out') as HTMLButtonElement).disabled).toBe(true);
  });

  it('breadcrumbs list the path so far, mark the current level, and jump back', () => {
    render(<LayeredZoom {...props('layered_zoom', { ...data, ...alt }, 'ar', 2)} />);
    expect(screen.getByTestId('crumb-2').getAttribute('aria-current')).toBe('step');
    expect(screen.getByRole('navigation').getAttribute('aria-label')).toBe('مسار التقريب');
    fireEvent.click(screen.getByTestId('crumb-0'));
    expect(screen.getByTestId('zoom-text').textContent).toBe('الشركة كلها');
    expect(screen.queryByTestId('crumb-1')).toBeNull();
  });

  it('keyboard path: crumbs and zoom controls are native buttons that take focus', () => {
    render(<LayeredZoom {...props('layered_zoom', { ...data, ...alt })} />);
    const zin = screen.getByTestId('zoom-in');
    zin.focus();
    expect(document.activeElement).toBe(zin);
    expect(screen.getByTestId('crumb-0').tagName).toBe('BUTTON');
  });
});
