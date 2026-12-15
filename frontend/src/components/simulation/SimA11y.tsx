import { useCallback, useEffect, useRef, useState } from 'react';
import type { ComponentType, KeyboardEvent } from 'react';
import { MotionConfig } from 'framer-motion';
import { useTranslation } from 'react-i18next';
import { DescriptionRegion, nextIndex } from '../cards/experience/a11y';

/**
 * P27-07b: accessibility wrapper for the simulation visuals. It adds, around an existing visual:
 * - a polite text description (scene spec `a11y.description` / `a11y.description_ar`), or a neutral
 *   generic label when the spec has none (nothing is invented);
 * - the keyboard model: arrow keys step between buttons, Enter and Space use the native button,
 *   Esc leaves the visual and gives focus back to where it came from;
 * - a reduced-motion switch, on by default when the system asks for it.
 * The wrapped visual is not changed.
 *
 * shortcut: arrow stepping covers native buttons only; drag handles keep the dnd-kit keyboard
 * sensor (they are skipped), text fields keep their own arrow keys. Upgrade: per-visual roving focus.
 */

interface A11ySpec {
  description?: unknown;
  description_ar?: unknown;
}

const isSpec = (v: unknown): v is A11ySpec => typeof v === 'object' && v !== null;

/** Finds `a11y` on the usual scene-spec carriers of a visual's props. Strings only; else ''. */
export function pickDescription(props: Record<string, unknown>, lang: 'en' | 'ar'): string {
  const tasks = Array.isArray(props.tasks) ? (props.tasks as Array<Record<string, unknown>>) : [];
  const first = tasks[0];
  const carriers: unknown[] = [
    props.a11y,
    (props.scene as Record<string, unknown> | undefined)?.a11y,
    (props.phase as Record<string, unknown> | undefined)?.a11y,
    (props.evaluation as Record<string, unknown> | undefined)?.a11y,
    first?.a11y,
    (first?.context as Record<string, unknown> | undefined)?.a11y,
  ];
  const spec = carriers.find(isSpec);
  if (!spec) return '';
  const en = typeof spec.description === 'string' ? spec.description.trim() : '';
  const ar = typeof spec.description_ar === 'string' ? spec.description_ar.trim() : '';
  return lang === 'ar' ? ar || en : en || ar;
}

function systemWantsReducedMotion(): boolean {
  return typeof window !== 'undefined' && typeof window.matchMedia === 'function'
    && window.matchMedia('(prefers-reduced-motion: reduce)').matches;
}

const FOCUSABLE = 'button:not([disabled])';
// Roles whose widgets handle arrows, Home and End themselves.
const OWNS_KEYS = /^(tab|menuitem|menuitemradio|menuitemcheckbox|radio|option|slider|spinbutton|combobox|treeitem|gridcell|switch)$/;
const OWNS_KEYS_PARENT = '[role="tablist"],[role="menu"],[role="menubar"],[role="radiogroup"],[role="listbox"],[role="slider"],[role="toolbar"],[role="tree"],[role="grid"]';

interface Opts {
  /** Esc gives focus back to the opener. Off for panels that cannot be closed (HUD). */
  closable?: boolean;
  /** Show the reduced-motion switch. Off for fixed overlays (HUD, side panel). */
  toggle?: boolean;
}

export function withSimA11y<P extends object>(Inner: ComponentType<P>, opts: Opts = {}): ComponentType<P> {
  const { toggle = true, closable = true } = opts;
  const Wrapped = (props: P) => {
    const { t, i18n } = useTranslation();
    const lang: 'en' | 'ar' = (i18n?.language ?? 'en').startsWith('ar') ? 'ar' : 'en';
    const [reduced, setReduced] = useState(systemWantsReducedMotion);
    const root = useRef<HTMLDivElement>(null);
    const cameFrom = useRef<HTMLElement | null>(null);

    useEffect(() => {
      if (typeof window.matchMedia !== 'function') return;
      const mq = window.matchMedia('(prefers-reduced-motion: reduce)');
      const on = (e: MediaQueryListEvent) => setReduced(e.matches);
      mq.addEventListener?.('change', on);
      return () => mq.removeEventListener?.('change', on);
    }, []);

    const description = pickDescription(props as Record<string, unknown>, lang);
    const text = description || t('p27A11y.simGenericLabel');

    const onFocus = useCallback((e: React.FocusEvent<HTMLDivElement>) => {
      const from = e.relatedTarget as HTMLElement | null;
      if (from && !root.current?.contains(from)) cameFrom.current = from;
    }, []);

    const onKeyDown = (e: KeyboardEvent<HTMLDivElement>) => {
      if (e.defaultPrevented) return;
      if (e.key === 'Escape') {
        // Esc cancels a drag (dnd-kit sets aria-pressed on the dragged handle); never leave then.
        if (!closable || root.current?.querySelector('[aria-roledescription][aria-pressed="true"]')) return;
        const back = cameFrom.current;
        if (back && back.isConnected) back.focus();
        return;
      }
      // Arrows, Home and End: only a plain button (or the wrapper itself) is handled. Inputs,
      // selects, textareas, drag handles and widgets that own these keys keep them.
      const target = e.target as HTMLElement;
      if (target !== e.currentTarget && (target.tagName !== 'BUTTON' || OWNS_KEYS.test(target.getAttribute('role') ?? '')
        || target.hasAttribute('aria-roledescription') || target.closest(OWNS_KEYS_PARENT))) return;

      const buttons = Array.from(root.current?.querySelectorAll<HTMLElement>(FOCUSABLE) ?? []);
      const at = buttons.indexOf(target);
      const next = nextIndex(e.key, at, buttons.length, lang === 'ar');
      if (at < 0 || next === null) return;
      e.preventDefault();
      buttons[next]?.focus();
    };

    return (
      <MotionConfig reducedMotion={reduced ? 'always' : 'user'}>
        <div
          ref={root}
          role="group"
          tabIndex={-1}
          aria-label={t('p27A11y.simRegionLabel')}
          data-sim-a11y=""
          data-reduced-motion={reduced ? 'true' : 'false'}
          dir={lang === 'ar' ? 'rtl' : undefined}
          onFocus={onFocus}
          onKeyDown={onKeyDown}
          className="outline-none"
        >
          {reduced && (
            <style>{'[data-sim-a11y][data-reduced-motion="true"] *{animation:none!important;transition:none!important;scroll-behavior:auto!important}'}</style>
          )}
          <DescriptionRegion text={text} lang={lang} />
          {toggle && (
            <div className="flex justify-end px-6 pt-2">
              <button
                type="button"
                aria-pressed={reduced}
                onClick={() => setReduced(r => !r)}
                className="rounded border border-gray-500 bg-gray-800 px-3 py-1 text-xs text-gray-100"
              >
                {t('p27A11y.reduceMotion')}
              </button>
            </div>
          )}
          <Inner {...props} />
        </div>
      </MotionConfig>
    );
  };
  Wrapped.displayName = `withSimA11y(${Inner.displayName || Inner.name || 'Visual'})`;
  return Wrapped;
}
