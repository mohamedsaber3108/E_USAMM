import { useCallback, useEffect, useRef, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import { Search } from 'lucide-react';
import {
  CommandDialog,
  CommandEmpty,
  CommandGroup,
  CommandInput,
  CommandItem,
  CommandList,
} from '@/components/ui/command';
import { DialogDescription, DialogTitle } from '@/components/ui/dialog';
import { useAdminGuard } from '@/components/admin/AdminShared';
import { ADMIN_NAV_GROUPS } from './adminConfig';
import { useEnabledFlags } from '@/admin/design/useEnabledFlags';
import { isNavItemVisible } from '@/admin/design/navConfig';
import { NAV_GROUP_KEYS, NAV_ITEM_KEYS } from '@/admin/design/navKeys';

/**
 * ADM-02: Ctrl+K / Cmd+K palette to jump to any admin page.
 * GlobalSearch also uses Ctrl+K (document, bubble phase). While the admin
 * layout is mounted this handler runs first (window, capture) and stops the
 * event, so only the admin palette opens. It is removed on unmount.
 */
export default function AdminCommandPalette() {
  const { t } = useTranslation();
  const navigate = useNavigate();
  const { user } = useAdminGuard();
  const isSuper = Boolean(user?.is_superuser);
  const { isOn } = useEnabledFlags(Boolean(user?.is_staff));
  const [open, setOpen] = useState(false);
  const isMac = typeof navigator !== 'undefined' && /Mac|iPhone|iPad/.test(navigator.platform);
  const buttonRef = useRef<HTMLButtonElement>(null);
  const picked = useRef(false);
  // The element that had focus when the palette opened (a form field, or the button).
  const opener = useRef<HTMLElement | null>(null);
  const openFrom = useCallback((el: Element | null) => {
    opener.current = el instanceof HTMLElement ? el : null;
    setOpen(true);
  }, []);

  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      // e.key first, so Latin layouts (incl. Dvorak, where KeyK is V) keep Ctrl+V paste.
      // e.code only when the layout gives a non-Latin letter (Arabic), so Ctrl+K still works there.
      const key = (e.key ?? '').toLowerCase();
      // Dead, Process (IME) and Unidentified keys are not letters, so they never fall back.
      const isK = /^[a-z]$/.test(key) ? key === 'k' : /^\p{L}$/u.test(key) && e.code === 'KeyK';
      // Ctrl+Shift+K is left to the browser and editors; nothing fires while an IME is composing.
      if (isK && (e.metaKey || e.ctrlKey) && !e.altKey && !e.shiftKey && !e.isComposing) {
        e.preventDefault();
        e.stopPropagation();
        setOpen((v) => {
          if (!v) opener.current = document.activeElement instanceof HTMLElement ? document.activeElement : null;
          return !v;
        });
      }
    };
    window.addEventListener('keydown', onKey, true);
    return () => window.removeEventListener('keydown', onKey, true);
  }, []);

  const onOpenChange = useCallback((next: boolean) => {
    setOpen(next);
    if (!next) {
      // After a pick the page moves focus to the new page; otherwise return it to where the user was.
      if (!picked.current) {
        const back = opener.current && document.contains(opener.current) ? opener.current : buttonRef.current;
        setTimeout(() => back?.focus(), 0);
      }
      picked.current = false;
    }
  }, []);

  const go = (path: string) => {
    picked.current = true;
    setOpen(false);
    navigate(path);
  };

  return (
    <>
      <button
        ref={buttonRef}
        type="button"
        className="flex w-full items-center gap-2 px-4 py-3 text-sm text-gray-700 hover:bg-gray-100 dark:text-gray-300 dark:hover:bg-gray-800"
        aria-haspopup="dialog"
        aria-keyshortcuts="Control+K Meta+K"
        onClick={(e) => openFrom(e.currentTarget)}
      >
        <Search className="h-4 w-4" aria-hidden="true" />
        <span className="flex-1 text-start">{t('adminPalette.button')}</span>
        <kbd dir="ltr" aria-hidden="true" className="hidden rounded border px-1.5 py-0.5 font-mono text-xs lg:inline">
          {isMac ? '⌘ K' : 'Ctrl K'}
        </kbd>
      </button>
      <CommandDialog open={open} onOpenChange={onOpenChange}>
        <DialogTitle className="sr-only">{t('adminPalette.label')}</DialogTitle>
        <DialogDescription className="sr-only">{t('adminPalette.placeholder')}</DialogDescription>
        <CommandInput placeholder={t('adminPalette.placeholder')} aria-label={t('adminPalette.label')} />
        <CommandList>
          <CommandEmpty>{t('adminPalette.empty')}</CommandEmpty>
          {ADMIN_NAV_GROUPS.map((group) => {
            const items = group.items.filter((i) => (!i.superuserOnly || isSuper) && isNavItemVisible(i, isOn));
            if (items.length === 0) return null;
            return (
              <CommandGroup key={group.key} heading={t(NAV_GROUP_KEYS[group.key])}>
                {items.map((item) => {
                  const label = t(NAV_ITEM_KEYS[item.labelKey]);
                  return (
                    <CommandItem
                      key={item.path}
                      value={label}
                      keywords={[item.labelKey]}
                      onSelect={() => go(item.path)}
                      className="cursor-pointer"
                    >
                      {label}
                    </CommandItem>
                  );
                })}
              </CommandGroup>
            );
          })}
        </CommandList>
      </CommandDialog>
    </>
  );
}
