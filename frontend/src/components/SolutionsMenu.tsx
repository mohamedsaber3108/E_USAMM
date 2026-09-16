import { Link } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import { User, Building2, Landmark, ArrowRight } from 'lucide-react';
import {
  NavigationMenu,
  NavigationMenuList,
  NavigationMenuItem,
  NavigationMenuTrigger,
  NavigationMenuContent,
  NavigationMenuLink,
} from '@/components/ui/navigation-menu';

interface AudienceItem {
  to: string;
  title: string;
  desc: string;
  icon: typeof User;
  tint: string;
}

/**
 * Premium audience-segmentation dropdown ("Solutions") built on the installed
 * Radix navigation-menu primitive. Keyboard-accessible, touch-friendly, and
 * RTL-aware (uses logical properties). Additive: does not replace any existing
 * nav link. Routes point at the audience landing pages under /solutions/*.
 */
export function SolutionsMenu() {
  const { t } = useTranslation();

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

  return (
    <NavigationMenu className="relative">
      <NavigationMenuList>
        <NavigationMenuItem>
          <NavigationMenuTrigger className="h-9 px-3.5 text-sm font-medium text-muted-foreground hover:text-foreground data-[state=open]:text-foreground bg-transparent hover:bg-transparent data-[state=open]:bg-transparent">
            {t('nav.solutions')}
          </NavigationMenuTrigger>
          <NavigationMenuContent>
            <div className="w-[min(92vw,560px)] p-4">
              <p className="px-2 pb-2 text-xs font-semibold uppercase tracking-wide text-muted-foreground">
                {t('nav.solutionsFor')}
              </p>
              <ul className="grid gap-1">
                {audiences.map((a) => {
                  const Icon = a.icon;
                  return (
                    <li key={a.to}>
                      <NavigationMenuLink asChild>
                        <Link
                          to={a.to}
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
                      </NavigationMenuLink>
                    </li>
                  );
                })}
              </ul>
              <div className="mt-2 border-t border-border/60 pt-2">
                <NavigationMenuLink asChild>
                  <Link
                    to="/solutions"
                    className="flex items-center justify-between rounded-lg px-3 py-2 text-sm font-medium text-primary transition-colors hover:bg-primary/5 focus-visible:bg-primary/5 focus-visible:outline-none"
                  >
                    {t('nav.exploreSolutions')}
                    <ArrowRight className="h-4 w-4 rtl:rotate-180" aria-hidden="true" />
                  </Link>
                </NavigationMenuLink>
              </div>
            </div>
          </NavigationMenuContent>
        </NavigationMenuItem>
      </NavigationMenuList>
    </NavigationMenu>
  );
}
