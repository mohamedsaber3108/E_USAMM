import { useState, useEffect, useCallback } from 'react';
import { useNavigate } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import { useQuery } from '@tanstack/react-query';
import {
  CommandDialog,
  CommandInput,
  CommandList,
  CommandEmpty,
  CommandGroup,
  CommandItem,
} from '@/components/ui/command';
import { Badge } from '@/components/ui/badge';
import client from '@/api/client';
import { useAuth } from '@/contexts/AuthContext';
import {
  BookOpen,
  Play,
  Library,
  Briefcase,
  Search,
  LayoutDashboard,
  Users,
  Package,
  GraduationCap,
  Activity,
  FileText,
  Trophy,
  Sparkles,
  BookOpenCheck,
  ShieldCheck,
} from 'lucide-react';

interface SearchResult {
  type: 'course' | 'simulation' | 'knowledge' | 'career';
  id: number;
  title: string;
  title_ar: string;
  subtitle: string;
  url: string;
  meta: Record<string, unknown>;
}

const typeConfig = {
  course: { icon: BookOpen, label: 'Course', color: 'bg-blue-100 text-blue-700' },
  simulation: { icon: Play, label: 'Simulation', color: 'bg-purple-100 text-purple-700' },
  knowledge: { icon: Library, label: 'Source', color: 'bg-teal-100 text-teal-700' },
  career: { icon: Briefcase, label: 'Career', color: 'bg-amber-100 text-amber-700' },
};

export default function GlobalSearch() {
  const [open, setOpen] = useState(false);
  const [query, setQuery] = useState('');
  const navigate = useNavigate();
  const { i18n } = useTranslation();
  const { user } = useAuth();
  const isAr = i18n.language === 'ar';
  const isAdmin = !!(user?.is_staff || user?.is_superuser);

  useEffect(() => {
    const down = (e: KeyboardEvent) => {
      if (e.key === 'k' && (e.metaKey || e.ctrlKey)) {
        e.preventDefault();
        setOpen((prev) => !prev);
      }
    };
    document.addEventListener('keydown', down);
    return () => document.removeEventListener('keydown', down);
  }, []);

  const { data: results = [] } = useQuery({
    queryKey: ['global-search', query],
    queryFn: async () => {
      if (query.length < 2) return [];
      const res = await client.get('/search/', { params: { q: query, limit: 15 } });
      return res.data.results as SearchResult[];
    },
    enabled: query.length >= 2,
    staleTime: 30000,
  });

  const handleSelect = useCallback((url: string) => {
    setOpen(false);
    setQuery('');
    if (url.startsWith('http')) {
      window.open(url, '_blank');
    } else {
      navigate(url);
    }
  }, [navigate]);

  const grouped = results.reduce((acc, item) => {
    if (!acc[item.type]) acc[item.type] = [];
    acc[item.type].push(item);
    return acc;
  }, {} as Record<string, SearchResult[]>);

  return (
    <>
      <button
        onClick={() => setOpen(true)}
        className="flex items-center gap-2 px-3 py-1.5 text-sm text-muted-foreground bg-muted/50 border rounded-lg hover:bg-muted transition-colors"
      >
        <Search className="w-4 h-4" />
        <span className="hidden sm:inline">{isAr ? 'بحث...' : 'Search...'}</span>
        <kbd className="hidden sm:inline-flex items-center gap-0.5 px-1.5 py-0.5 text-xs bg-background border rounded font-mono">
          <span className="text-xs">⌘</span>K
        </kbd>
      </button>

      <CommandDialog open={open} onOpenChange={setOpen}>
        <CommandInput
          placeholder={isAr ? 'ابحث في الدورات، المحاكاة، المصادر...' : 'Search courses, simulations, sources...'}
          value={query}
          onValueChange={setQuery}
        />
        <CommandList>
          <CommandEmpty>
            {query.length < 2
              ? (isAr ? 'اكتب حرفين على الأقل للبحث' : 'Type at least 2 characters to search')
              : (isAr ? 'لا توجد نتائج' : 'No results found.')}
          </CommandEmpty>

          {isAdmin && query.length < 2 && (
            <CommandGroup heading={isAr ? 'لوحة التحكم' : 'Admin'}>
              {[
                { label: isAr ? 'لوحة التحكم' : 'Dashboard', url: '/admin', icon: LayoutDashboard },
                { label: isAr ? 'إدارة المستخدمين' : 'Manage Users', url: '/admin/users', icon: Users },
                { label: isAr ? 'إدارة الدورات' : 'Manage Courses', url: '/admin/courses', icon: GraduationCap },
                { label: isAr ? 'إدارة الحزم' : 'Manage Bundles', url: '/admin/bundles', icon: Package },
                { label: isAr ? 'مولد المحاكاة' : 'Simulation Generator', url: '/admin/simulations/generate', icon: Sparkles },
                { label: isAr ? 'صحة النظام' : 'System Health', url: '/admin/system-health', icon: Activity },
                { label: isAr ? 'النسخ الاحتياطي' : 'Backups', url: '/admin/backup', icon: Activity },
                { label: isAr ? 'الخدمات المتصلة' : 'Integrations', url: '/admin/integrations', icon: Activity },
                { label: isAr ? 'مفاتيح الميزات' : 'Feature switches', url: '/admin/feature-flags', icon: Activity },
                { label: isAr ? 'سجل المراجعة' : 'Audit Log', url: '/admin/audit-log', icon: FileText },
                { label: isAr ? 'تحليلات المتصدرين' : 'Leaderboard Analytics', url: '/admin/leaderboard-analytics', icon: Trophy },
                { label: isAr ? 'مسارات التعلم' : 'Learning Paths', url: '/admin/learning-paths', icon: BookOpenCheck },
                { label: isAr ? 'معايير المحتوى' : 'Content Standards', url: '/admin/content-standards', icon: ShieldCheck },
              ].map((item) => (
                <CommandItem
                  key={item.url}
                  value={item.label}
                  onSelect={() => handleSelect(item.url)}
                  className="flex items-center gap-3 cursor-pointer"
                >
                  <item.icon className="w-4 h-4 shrink-0 text-muted-foreground" />
                  <span className="text-sm">{item.label}</span>
                </CommandItem>
              ))}
            </CommandGroup>
          )}

          {Object.entries(grouped).map(([type, items]) => {
            const config = typeConfig[type as keyof typeof typeConfig];
            const Icon = config?.icon || Search;

            return (
              <CommandGroup key={type} heading={config?.label || type}>
                {items.map((item) => (
                  <CommandItem
                    key={`${item.type}-${item.id}`}
                    value={`${item.title} ${item.title_ar} ${item.subtitle}`}
                    onSelect={() => handleSelect(item.url)}
                    className="flex items-center gap-3 cursor-pointer"
                  >
                    <Icon className="w-4 h-4 shrink-0 text-muted-foreground" />
                    <div className="flex-1 min-w-0">
                      <p className="text-sm font-medium truncate">
                        {isAr && item.title_ar ? item.title_ar : item.title}
                      </p>
                      {item.subtitle && (
                        <p className="text-xs text-muted-foreground truncate">{item.subtitle}</p>
                      )}
                    </div>
                    <Badge variant="outline" className={`text-xs shrink-0 ${config?.color || ''}`}>
                      {config?.label || type}
                    </Badge>
                  </CommandItem>
                ))}
              </CommandGroup>
            );
          })}
        </CommandList>
      </CommandDialog>
    </>
  );
}
