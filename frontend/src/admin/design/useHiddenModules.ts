import { useEffect, useState } from 'react';
import { adminApi } from '@/api/admin';

/** Nav label keys the server says to hide (switch off or health failing). On any error: hide nothing. */
export function useHiddenModules(enabled: boolean): string[] {
  const [hidden, setHidden] = useState<string[]>([]);
  useEffect(() => {
    if (!enabled) return;
    let alive = true;
    adminApi
      .modules()
      .then((res) => {
        if (alive) setHidden(res.data.modules.filter((m) => !m.visible).map((m) => m.key));
      })
      .catch(() => {
        /* menu hint only: keep every item */
      });
    return () => {
      alive = false;
    };
  }, [enabled]);
  return hidden;
}
