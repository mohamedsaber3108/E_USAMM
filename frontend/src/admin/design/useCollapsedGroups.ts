import { useCallback, useState } from 'react';

export const NAV_STATE_KEY = 'admin.nav.collapsed';

function read(): string[] {
  try {
    const v = JSON.parse(window.localStorage.getItem(NAV_STATE_KEY) || '[]');
    return Array.isArray(v) ? v.filter((k) => typeof k === 'string') : [];
  } catch {
    return [];
  }
}

/** Remembers which sidebar groups are collapsed, in localStorage. */
export function useCollapsedGroups() {
  const [collapsed, setCollapsed] = useState<string[]>(read);
  const toggle = useCallback((key: string) => {
    setCollapsed((prev) => {
      const next = prev.includes(key) ? prev.filter((k) => k !== key) : [...prev, key];
      try {
        window.localStorage.setItem(NAV_STATE_KEY, JSON.stringify(next));
      } catch {
        /* storage blocked: state still works for this visit */
      }
      return next;
    });
  }, []);
  return { collapsed, toggle };
}
