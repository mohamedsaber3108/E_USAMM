import { useSearchParams } from 'react-router-dom';
import { parseSort, type SortMode } from '@/lib/listOrder';

/** Sort value lives in ?sort=. Changing it replaces the history entry so Back is not filled. */
export function useSortMode() {
  const [searchParams, setSearchParams] = useSearchParams();
  const mode = parseSort(searchParams.get('sort'));
  const setMode = (next: SortMode) => {
    const p = new URLSearchParams(searchParams);
    if (next === 'recommended') p.delete('sort');
    else p.set('sort', next);
    setSearchParams(p, { replace: true });
  };
  return { mode, setMode };
}
