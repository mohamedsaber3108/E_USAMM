import { describe, it, expect, vi } from 'vitest';
import { render, screen, within, fireEvent } from '@testing-library/react';
import { MemoryRouter, useLocation, useNavigationType } from 'react-router-dom';
import CourseCard from './CourseCard';
import SortSelect from './SortSelect';
import { sortItems } from '@/lib/listOrder';
import type { CourseListItem } from '@/api';

vi.mock('react-i18next', () => ({
  useTranslation: () => ({
    t: (key: string, opts?: Record<string, unknown>) => (opts ? `${key}|${Object.values(opts).join(',')}` : key),
    i18n: { language: 'en' },
  }),
}));

vi.mock('@/components/CoursePrice', () => ({
  CoursePrice: () => <span>price</span>,
}));

function makeCourse(over: Partial<CourseListItem> = {}): CourseListItem {
  return {
    id: 1,
    title: 'Intro to Data',
    slug: 'intro-data',
    category_name: 'Data',
    difficulty: 'intermediate',
    duration_hours: 6,
    total_cards: 40,
    average_rating: '4.5',
    instructor_name: 'Dr Sara',
    is_featured: false,
    is_enrolled: false,
    user_progress: null,
    thumbnail: null,
    learning_outcomes: ['One', 'Two', 'Three', 'Four'],
    ...over,
  } as unknown as CourseListItem;
}

const renderCard = (c: CourseListItem) =>
  render(
    <MemoryRouter>
      <CourseCard course={c} />
    </MemoryRouter>,
  );

describe('CourseCard', () => {
  it('shows level, duration, instructor and at most 3 outcomes', () => {
    renderCard(makeCourse());
    expect(screen.getByTestId('course-level').textContent).toBe('courses.intermediate');
    expect(screen.getByText('courseCard.hours|6')).toBeTruthy();
    expect(screen.getByText('Dr Sara')).toBeTruthy();
    expect(screen.getAllByRole('listitem')).toHaveLength(3);
    expect(screen.queryByText('Four')).toBeNull();
  });

  it('gives the rating as text and hides it when 0 or empty', () => {
    const { unmount } = renderCard(makeCourse());
    expect(screen.getByText('courseCard.rating|4.5')).toBeTruthy();
    unmount();
    renderCard(makeCourse({ average_rating: '0.00' }));
    expect(screen.queryByText(/courseCard\.rating/)).toBeNull();
    expect(screen.queryByText(/★/)).toBeNull();
  });

  it('hides rating for an empty string', () => {
    renderCard(makeCourse({ average_rating: '' }));
    expect(screen.queryByText(/★/)).toBeNull();
  });

  it('shows progress only when enrolled, with aria-valuenow', () => {
    const { unmount } = renderCard(makeCourse());
    expect(screen.queryByRole('progressbar')).toBeNull();
    unmount();
    renderCard(
      makeCourse({
        is_enrolled: true,
        user_progress: { progress_percentage: 42.4, cards_revealed: 3, points_earned: 0, status: 'in_progress' },
      }),
    );
    const bar = screen.getByRole('progressbar');
    expect(bar.getAttribute('aria-valuenow')).toBe('42');
    expect(screen.getByText('courseCard.progress|42')).toBeTruthy();
  });

  it('is one link named by the title', () => {
    renderCard(makeCourse());
    const links = screen.getAllByRole('link');
    expect(links).toHaveLength(1);
    expect(links[0].getAttribute('href')).toBe('/courses/intro-data');
    expect(screen.getByRole('link', { name: 'Intro to Data' })).toBe(links[0]);
  });
});

describe('sortItems', () => {
  type Row = { id: string; f: boolean; p: boolean; n: number; c: number };
  const rows: Row[] = [
    { id: 'a', f: false, p: false, n: 50, c: 1 },
    { id: 'b', f: false, p: true, n: 5, c: 2 },
    { id: 'c', f: true, p: false, n: 1, c: 3 },
    { id: 'd', f: false, p: false, n: 50, c: 9 },
    { id: 'e', f: false, p: false, n: 7, c: 4 },
  ];
  const keys = { featured: (r: Row) => r.f, inProgress: (r: Row) => r.p, popularity: (r: Row) => r.n, created: (r: Row) => r.c };

  it('recommended: featured, in progress, popularity, newest', () => {
    expect(sortItems(rows, 'recommended', keys).map((r) => r.id)).toEqual(['c', 'b', 'd', 'a', 'e']);
  });
  it('popular and newest', () => {
    expect(sortItems(rows, 'popular', keys).map((r) => r.id)).toEqual(['a', 'd', 'e', 'b', 'c']);
    expect(sortItems(rows, 'newest', keys).map((r) => r.id)).toEqual(['d', 'e', 'c', 'b', 'a']);
  });
  it('keeps API order on ties and does not change the input', () => {
    const copy = [...rows];
    const out = sortItems(rows, 'newest', { ...keys, created: undefined });
    expect(out.map((r) => r.id)).toEqual(['a', 'b', 'c', 'd', 'e']);
    expect(rows).toEqual(copy);
  });
});

describe('SortSelect', () => {
  function Probe() {
    const loc = useLocation();
    const nav = useNavigationType();
    return <p data-testid="probe">{`${loc.search}|${nav}`}</p>;
  }

  it('writes ?sort= with replace, and removes it for the default', async () => {
    render(
      <MemoryRouter initialEntries={['/bundles?x=1']}>
        <SortSelect />
        <Probe />
      </MemoryRouter>,
    );
    const select = screen.getByRole('combobox');
    fireEvent.change(select, { target: { value: 'popular' } });
    expect(within(screen.getByTestId('probe')).getByText('?x=1&sort=popular|REPLACE')).toBeTruthy();
    fireEvent.change(select, { target: { value: 'recommended' } });
    expect(screen.getByTestId('probe').textContent).toBe('?x=1|REPLACE');
  });
});

describe('CourseCard review fixes', () => {
  it('the link description covers level, meta, price and progress', () => {
    renderCard(makeCourse({ user_progress: { progress_percentage: 40, cards_revealed: 4, points_earned: 0, status: 'in_progress' } }));
    const link = screen.getByRole('link');
    const ids = (link.getAttribute('aria-describedby') || '').split(' ');
    expect(ids).toHaveLength(4);
    const text = ids.map((id) => document.getElementById(id)?.textContent || '').join(' ');
    expect(text).toContain('courses.intermediate');
    expect(text).toContain('price');
    expect(text).toContain('courseCard.progress|40');
  });

  it('without progress the description has no progress part', () => {
    renderCard(makeCourse());
    const ids = (screen.getByRole('link').getAttribute('aria-describedby') || '').split(' ');
    expect(ids).toHaveLength(3);
  });

  it('badges and category drop letter-spacing in RTL so Arabic letters stay joined', () => {
    renderCard(makeCourse({ is_featured: true }));
    expect(screen.getByTestId('course-level').className).toContain('rtl:tracking-normal');
    expect(screen.getByText('courses.featured').className).toContain('rtl:tracking-normal');
    expect(screen.getByText('Data').className).toContain('rtl:tracking-normal');
  });

  it('SortSelect hides modes the page cannot honour', () => {
    render(
      <MemoryRouter initialEntries={['/courses?sort=popular']}>
        <SortSelect hide={['popular']} />
      </MemoryRouter>,
    );
    const select = screen.getByRole('combobox') as HTMLSelectElement;
    expect(Array.from(select.options).map((o) => o.value)).toEqual(['recommended', 'newest']);
    expect(select.value).toBe('recommended');
  });
});
