import { useSearchParams } from 'react-router-dom';
import { parseSort, type SortMode } from '@/lib/listOrder';

/** Sort value lives in ?sort=. Changing it replaces the history entry so Back is not filled. */
/** `hide`: modes the page cannot honour (e.g. no popularity data from the API); they fall back to recommended. */
export function useSortMode(hide: SortMode[] = []) {
  const [searchParams, setSearchParams] = useSearchParams();
  const parsed = parseSort(searchParams.get('sort'));
  const mode: SortMode = hide.includes(parsed) ? 'recommended' : parsed;
  const setMode = (next: SortMode) => {
    const p = new URLSearchParams(searchParams);
    if (next === 'recommended') p.delete('sort');
    else p.set('sort', next);
    setSearchParams(p, { replace: true });
  };
  return { mode, setMode };
}
