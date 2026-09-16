import { useState, useRef, useEffect } from 'react';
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
 * "Solutions" audience dropdown — self-contained, click-to-toggle popover.
 *
 * Deliberately simple and robust (no Radix navigation-menu, no hover timers):
 *  - click the trigger to open/close
 *  - opens on hover too (desktop convenience)
 *  - closes on outside click and Escape
 *  - solid opaque panel, high z-index, so it is always visible over any hero
 *  - shown for BOTH logged-in and logged-out users
 */
export function SolutionsMenu() {
  const { t } = useTranslation();
  const [open, setOpen] = useState(false);
  const ref = useRef<HTMLDivElement>(null);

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
      tint: 'text-blue-600 bg-blue-500/10',
    },
    {
      to: '/solutions/government',
      title: t('nav.forGovernment'),
      desc: t('nav.forGovernmentDesc'),
      icon: Landmark,
      tint: 'text-emerald-600 bg-emerald-500/10',
    },
  ];

  useEffect(() => {
    if (!open) return;
    const onDocClick = (e: MouseEvent) => {
      if (ref.current && !ref.current.contains(e.target as Node)) setOpen(false);
    };
    const onKey = (e: KeyboardEvent) => e.key === 'Escape' && setOpen(false);
    document.addEventListener('mousedown', onDocClick);
    document.addEventListener('keydown', onKey);
    return () => {
      document.removeEventListener('mousedown', onDocClick);
      document.removeEventListener('keydown', onKey);
    };
  }, [open]);

  return (
    <div
      ref={ref}
      className="relative"
      onMouseEnter={() => setOpen(true)}
      onMouseLeave={() => setOpen(false)}
    >
      <button
        type="button"
        aria-haspopup="true"
        aria-expanded={open}
        onClick={() => setOpen((v) => !v)}
        className={`flex items-center gap-1 rounded-lg px-3.5 py-2 text-sm font-medium transition-colors ${
          open ? 'text-foreground' : 'text-muted-foreground hover:text-foreground'
        }`}
      >
        {t('nav.solutions')}
        <ChevronDown className={`h-3.5 w-3.5 transition-transform ${open ? 'rotate-180' : ''}`} aria-hidden="true" />
      </button>

      <AnimatePresence>
        {open && (
          <motion.div
            initial={{ opacity: 0, y: 6 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0, y: 6 }}
            transition={{ duration: 0.15 }}
            role="menu"
            className="absolute start-0 top-[calc(100%+0.5rem)] z-[100] w-[min(92vw,540px)] rounded-2xl border border-gray-200 bg-white p-4 text-gray-900 shadow-2xl ring-1 ring-black/5 dark:border-gray-700 dark:bg-gray-900 dark:text-gray-100"
          >
            <p className="px-2 pb-2 text-xs font-semibold uppercase tracking-wide text-gray-500 dark:text-gray-400">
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
                      className="group flex items-start gap-3 rounded-xl p-3 transition-colors hover:bg-gray-100 dark:hover:bg-gray-800 focus-visible:bg-gray-100 dark:focus-visible:bg-gray-800 focus-visible:outline-none"
                    >
                      <span className={`flex h-10 w-10 shrink-0 items-center justify-center rounded-lg ${a.tint}`}>
                        <Icon className="h-5 w-5" aria-hidden="true" />
                      </span>
                      <span className="min-w-0">
                        <span className="flex items-center gap-1 text-sm font-semibold">
                          {a.title}
                          <ArrowRight className="h-3.5 w-3.5 opacity-0 -translate-x-1 transition-all group-hover:opacity-100 group-hover:translate-x-0 rtl:rotate-180" aria-hidden="true" />
                        </span>
                        <span className="mt-0.5 block text-xs leading-relaxed text-gray-500 dark:text-gray-400">
                          {a.desc}
                        </span>
                      </span>
                    </Link>
                  </li>
                );
              })}
            </ul>
            <div className="mt-2 border-t border-gray-200 pt-2 dark:border-gray-700">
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
