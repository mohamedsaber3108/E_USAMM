// EDU-FE-03 part 3 (accessibility): after a page change, move keyboard and screen-reader focus to the
// main content, so the next Tab does not start from the old page's spot in the navbar.
import { useEffect, useRef, type RefObject } from 'react';

/** Focus `target` whenever `pathname` changes; never on the first render. */
export function useRouteFocus(pathname: string, target: RefObject<HTMLElement | null>) {
  const first = useRef(true);
  useEffect(() => {
    if (first.current) {
      first.current = false;
      return;
    }
    // An open dialog keeps its focus (it traps focus itself).
    const active = typeof document !== 'undefined' ? document.activeElement : null;
    if (active instanceof Element && active.closest('[role="dialog"], [role="alertdialog"]')) return;
    target.current?.focus({ preventScroll: true });
  }, [pathname, target]);
}
