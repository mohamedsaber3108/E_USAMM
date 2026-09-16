import { useState, useRef, useEffect, useCallback } from 'react';
import { Link } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import { motion, AnimatePresence } from 'framer-motion';
import { User, Building2, Landmark, ArrowRight, ChevronDown } from 'lucide-react';

interface AudienceItem {
  to: string;
  title: string;
  desc: string;
  icon: typeof User;
  tint: string;
}

/**
 * "Solutions" audience dropdown.
 *
 * Rebuilt on a plain, self-contained popover (React state + absolute panel)
 * instead of Radix navigation-menu, whose viewport positioning was unreliable
 * inside the flex navbar (the panel would not open/appear). This version:
 *  - opens on hover (desktop) AND click/tap (touch), with a small close delay
 *  - closes on outside-click and on Escape
 *  - is keyboard accessible (button + aria-expanded, links focusable)
 *  - RTL-aware via logical properties
 * Routes point at the audience landing pages under /solutions/*.
 */
export function SolutionsMenu() {
  const { t } = useTranslation();
  const [open, setOpen] = useState(false);
  const containerRef = useRef<HTMLDivElement>(null);
  const closeTimer = useRef<ReturnType<typeof setTimeout>>();

  const audiences: AudienceItem[] = [
    {
      to: '/solutions/individuals',
      title: t('nav.forIndividuals'),
      desc: t('nav.forIndividualsDesc'),
      icon: User,
      tint: 'text-primary bg-primary/10',
    },
    {
      to: '/solutions/business',
      title: t('nav.forBusiness'),
      desc: t('nav.forBusinessDesc'),
      icon: Building2,
      tint: 'text-info bg-info/10',
    },
    {
      to: '/solutions/government',
      title: t('nav.forGovernment'),
      desc: t('nav.forGovernmentDesc'),
      icon: Landmark,
      tint: 'text-success bg-success/10',
    },
  ];

  const clearClose = useCallback(() => {
    if (closeTimer.current) clearTimeout(closeTimer.current);
  }, []);

  const scheduleClose = useCallback(() => {
    clearClose();
    closeTimer.current = setTimeout(() => setOpen(false), 140);
  }, [clearClose]);

  // Close on outside click + Escape
  useEffect(() => {
    if (!open) return;
    const onClick = (e: MouseEvent) => {
      if (containerRef.current && !containerRef.current.contains(e.target as Node)) {
        setOpen(false);
      }
    };
    const onKey = (e: KeyboardEvent) => {
      if (e.key === 'Escape') setOpen(false);
    };
    document.addEventListener('mousedown', onClick);
    document.addEventListener('keydown', onKey);
    return () => {
      document.removeEventListener('mousedown', onClick);
      document.removeEventListener('keydown', onKey);
    };
  }, [open]);

  useEffect(() => () => clearClose(), [clearClose]);

  return (
    <div
      ref={containerRef}
      className="relative"
      onMouseEnter={() => { clearClose(); setOpen(true); }}
      onMouseLeave={scheduleClose}
    >
      <button
        type="button"
        aria-haspopup="true"
        aria-expanded={open}
        onClick={() => setOpen((v) => !v)}
        className={`relative flex items-center gap-1 rounded-lg px-3.5 py-2 text-sm font-medium transition-colors ${
          open ? 'text-foreground' : 'text-muted-foreground hover:text-foreground'
        }`}
      >
        {t('nav.solutions')}
        <ChevronDown
          className={`h-3.5 w-3.5 transition-transform duration-200 ${open ? 'rotate-180' : ''}`}
          aria-hidden="true"
        />
      </button>

      <AnimatePresence>
        {open && (
          <motion.div
            initial={{ opacity: 0, y: 8, scale: 0.98 }}
            animate={{ opacity: 1, y: 0, scale: 1 }}
            exit={{ opacity: 0, y: 8, scale: 0.98 }}
            transition={{ duration: 0.16, ease: [0.22, 1, 0.36, 1] }}
            className="absolute start-0 top-full z-[60] mt-2 w-[min(92vw,540px)] rounded-2xl border border-border bg-white text-foreground dark:bg-gray-900 p-4 shadow-2xl shadow-black/20 ring-1 ring-black/5 backdrop-blur-none"
            role="menu"
          >
            <p className="px-2 pb-2 text-xs font-semibold uppercase tracking-wide text-muted-foreground">
              {t('nav.solutionsFor')}
            </p>
            <ul className="grid gap-1">
              {audiences.map((a) => {
                const Icon = a.icon;
                return (
                  <li key={a.to}>
                    <Link
                      to={a.to}
                      role="menuitem"
                      onClick={() => setOpen(false)}
                      className="group flex items-start gap-3 rounded-xl p-3 transition-colors hover:bg-accent/60 focus-visible:bg-accent/60 focus-visible:outline-none"
                    >
                      <span className={`flex h-10 w-10 shrink-0 items-center justify-center rounded-lg ${a.tint}`}>
                        <Icon className="h-5 w-5" aria-hidden="true" />
                      </span>
                      <span className="min-w-0">
                        <span className="flex items-center gap-1 text-sm font-semibold text-foreground">
                          {a.title}
                          <ArrowRight className="h-3.5 w-3.5 opacity-0 -translate-x-1 transition-all group-hover:opacity-100 group-hover:translate-x-0 rtl:rotate-180" aria-hidden="true" />
                        </span>
                        <span className="mt-0.5 block text-xs leading-relaxed text-muted-foreground">
                          {a.desc}
                        </span>
                      </span>
                    </Link>
                  </li>
                );
              })}
            </ul>
            <div className="mt-2 border-t border-border/60 pt-2">
              <Link
                to="/solutions"
                role="menuitem"
                onClick={() => setOpen(false)}
                className="flex items-center justify-between rounded-lg px-3 py-2 text-sm font-medium text-primary transition-colors hover:bg-primary/5 focus-visible:bg-primary/5 focus-visible:outline-none"
              >
                {t('nav.exploreSolutions')}
                <ArrowRight className="h-4 w-4 rtl:rotate-180" aria-hidden="true" />
              </Link>
            </div>
          </motion.div>
        )}
      </AnimatePresence>
    </div>
  );
}
