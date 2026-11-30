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
import { useAdminGuard } from '@/components/admin/AdminShared';
import { ADMIN_NAV_GROUPS } from './adminConfig';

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
  const [open, setOpen] = useState(false);
  const buttonRef = useRef<HTMLButtonElement>(null);
  const picked = useRef(false);

  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if (e.key.toLowerCase() === 'k' && (e.metaKey || e.ctrlKey) && !e.altKey) {
        e.preventDefault();
        e.stopPropagation();
        setOpen((v) => !v);
      }
    };
    window.addEventListener('keydown', onKey, true);
    return () => window.removeEventListener('keydown', onKey, true);
  }, []);

  const onOpenChange = useCallback((next: boolean) => {
    setOpen(next);
    if (!next) {
      // After a pick the page moves focus to the new page; otherwise return it to the button.
      if (!picked.current) setTimeout(() => buttonRef.current?.focus(), 0);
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
        onClick={() => setOpen(true)}
      >
        <Search className="h-4 w-4" aria-hidden="true" />
        <span className="flex-1 text-start">{t('adminPalette.button')}</span>
        <kbd className="hidden rounded border px-1.5 py-0.5 font-mono text-xs lg:inline">Ctrl K</kbd>
      </button>
      <CommandDialog open={open} onOpenChange={onOpenChange}>
        <CommandInput placeholder={t('adminPalette.placeholder')} aria-label={t('adminPalette.label')} />
        <CommandList>
          <CommandEmpty>{t('adminPalette.empty')}</CommandEmpty>
          {ADMIN_NAV_GROUPS.map((group) => {
            const items = group.items.filter((i) => !i.superuserOnly || isSuper);
            if (items.length === 0) return null;
            return (
              <CommandGroup key={group.key} heading={t(`adminNav.groups.${group.key}`)}>
                {items.map((item) => {
                  const label = t(`adminNav.items.${item.labelKey}`);
                  return (
                    <CommandItem
                      key={item.path}
                      value={`${label} ${item.path}`}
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
