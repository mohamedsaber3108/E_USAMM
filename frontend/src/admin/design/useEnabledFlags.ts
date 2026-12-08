import { useEffect, useState } from 'react';
import { adminApi } from '@/api/admin';

export interface EnabledFlags {
  loaded: boolean;
  /** True only when the server lists the flag and it is on. Unknown or failed lookups mean off. */
  isOn: (key?: string) => boolean;
}

/** Flag keys the server reports as on (admin feature-flags list). On any error: every flag is off. */
export function useEnabledFlags(enabled = true): EnabledFlags {
  const [on, setOn] = useState<string[]>([]);
  const [loaded, setLoaded] = useState(false);
  useEffect(() => {
    if (!enabled) return;
    let alive = true;
    Promise.resolve()
      .then(() => adminApi.featureFlags.list())
      .then((res) => {
        if (alive) setOn(res.data.modules.filter((m) => m.enabled).map((m) => m.key.toUpperCase()));
      })
      .catch(() => {
        /* keep every gated item hidden */
      })
      .finally(() => {
        if (alive) setLoaded(true);
      });
    return () => {
      alive = false;
    };
  }, [enabled]);
  return { loaded, isOn: (key) => !key || on.includes(key.toUpperCase()) };
}
