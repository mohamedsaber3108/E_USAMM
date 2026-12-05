import { useState, useMemo } from 'react';
import { useQuery } from '@tanstack/react-query';
import { useTranslation } from 'react-i18next';
import { motion, type Variants } from 'framer-motion';
import SEO from '@/components/SEO';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs';
import { Badge } from '@/components/ui/badge';
import { Skeleton } from '@/components/LoadingSpinner';
import client from '@/api/client';
import {
  BookOpen,
  Library,
  Search,
  Star,
  ExternalLink,
  Filter,
  Globe,
  FileText,
  Video,
  GraduationCap,
  Database,
  Users,
  BookMarked,
  Newspaper,
  Link2,
  ShieldCheck,
  FolderOpen,
} from 'lucide-react';

// --- Types ---

interface KnowledgeTag {
  id: number;
  name: string;
  slug: string;
}

interface KnowledgeSource {
  id: number;
  title: string;
  title_ar: string;
  source_type: string;
  source_type_display: string;
  credibility: number;
  authors: string;
  url: string;
  collection: number | null;
  tags: KnowledgeTag[];
  is_active: boolean;
  created_at: string;
}

interface SourceCollection {
  id: number;
  title: string;
  title_ar: string;
  description: string;
  slug: string;
  domain: number | null;
  is_active: boolean;
  source_count: number;
  created_at: string;
}

// --- Constants ---

const SOURCE_TYPE_ICONS: Record<string, typeof BookOpen> = {
  book: BookMarked,
  paper: FileText,
  article: Newspaper,
  url: Link2,
  video: Video,
  standard: ShieldCheck,
  documentation: FileText,
  course: GraduationCap,
  expert: Users,
  dataset: Database,
};

const SOURCE_TYPE_COLORS: Record<string, string> = {
  book: 'bg-blue-100 text-blue-700 dark:bg-blue-900/30 dark:text-blue-300',
  paper: 'bg-purple-100 text-purple-700 dark:bg-purple-900/30 dark:text-purple-300',
  article: 'bg-green-100 text-green-700 dark:bg-green-900/30 dark:text-green-300',
  url: 'bg-cyan-100 text-cyan-700 dark:bg-cyan-900/30 dark:text-cyan-300',
  video: 'bg-red-100 text-red-700 dark:bg-red-900/30 dark:text-red-300',
  standard: 'bg-amber-100 text-amber-700 dark:bg-amber-900/30 dark:text-amber-300',
  documentation: 'bg-indigo-100 text-indigo-700 dark:bg-indigo-900/30 dark:text-indigo-300',
  course: 'bg-teal-100 text-teal-700 dark:bg-teal-900/30 dark:text-teal-300',
  expert: 'bg-rose-100 text-rose-700 dark:bg-rose-900/30 dark:text-rose-300',
  dataset: 'bg-orange-100 text-orange-700 dark:bg-orange-900/30 dark:text-orange-300',
};

const SOURCE_TYPES = [
  { value: '', label: 'All Types', labelAr: 'جميع الأنواع' },
  { value: 'book', label: 'Book', labelAr: 'كتاب' },
  { value: 'paper', label: 'Paper', labelAr: 'ورقة بحثية' },
  { value: 'article', label: 'Article', labelAr: 'مقال' },
  { value: 'url', label: 'Web Resource', labelAr: 'مصدر إلكتروني' },
  { value: 'video', label: 'Video', labelAr: 'فيديو' },
  { value: 'standard', label: 'Standard', labelAr: 'معيار' },
  { value: 'documentation', label: 'Documentation', labelAr: 'توثيق' },
  { value: 'course', label: 'Course', labelAr: 'دورة' },
  { value: 'expert', label: 'Expert', labelAr: 'خبير' },
  { value: 'dataset', label: 'Dataset', labelAr: 'مجموعة بيانات' },
];

// --- Animation Variants ---

const containerVariants = {
  hidden: {},
  show: { transition: { staggerChildren: 0.06 } },
};

const itemVariants: Variants = {
  hidden: { opacity: 0, y: 20 },
  show: { opacity: 1, y: 0, transition: { duration: 0.4, ease: [0.22, 1, 0.36, 1] } },
};

// --- Helper Components ---

function CredibilityStars({ level }: { level: number }) {
  return (
    <div className="flex items-center gap-0.5" aria-label={`Credibility: ${level} out of 5`}>
      {Array.from({ length: 5 }, (_, i) => (
        <Star
          key={i}
          className={`w-3.5 h-3.5 ${
            i < level ? 'text-amber-400 fill-amber-400' : 'text-gray-300 dark:text-gray-600'
          }`}
        />
      ))}
    </div>
  );
}

function SourceCardSkeleton() {
  return (
    <div className="bg-white dark:bg-gray-800 rounded-xl border border-gray-200 dark:border-gray-700 p-5 space-y-3">
      <div className="flex items-start justify-between">
        <Skeleton className="w-16 h-5 rounded-full" />
        <Skeleton className="w-5 h-5 rounded" />
      </div>
      <Skeleton className="w-full h-5" />
      <Skeleton className="w-3/4 h-4" />
      <div className="flex items-center gap-2">
        <Skeleton className="w-20 h-4" />
        <Skeleton className="w-24 h-4" />
      </div>
    </div>
  );
}

function CollectionCardSkeleton() {
  return (
    <div className="bg-white dark:bg-gray-800 rounded-xl border border-gray-200 dark:border-gray-700 p-6 space-y-3">
      <Skeleton className="w-10 h-10 rounded-lg" />
      <Skeleton className="w-3/4 h-5" />
      <Skeleton className="w-full h-4" />
      <Skeleton className="w-1/3 h-6 rounded-full" />
    </div>
  );
}

// --- Main Component ---

export default function KnowledgeLibrary() {
  const { t, i18n } = useTranslation();
  const isAr = i18n.language === 'ar';
  const [searchTerm, setSearchTerm] = useState('');
  const [typeFilter, setTypeFilter] = useState('');

  // Fetch sources
  const {
    data: sourcesData = [],
    isLoading: sourcesLoading,
    error: sourcesError,
  } = useQuery({
    queryKey: ['public-knowledge-sources', searchTerm, typeFilter],
    // 403/401 means the library is switched off: do not retry.
    retry: (count, err) => {
      const s = (err as { response?: { status?: number } })?.response?.status;
      return s !== 403 && s !== 401 && count < 2;
    },
    queryFn: async () => {
      const params: Record<string, string> = {};
      if (searchTerm) params.search = searchTerm;
      if (typeFilter) params.source_type = typeFilter;
      const res = await client.get('/knowledge/sources/', { params });
      return res.data.results || res.data;
    },
  });

  // Fetch collections
  const {
    data: collectionsData = [],
    isLoading: collectionsLoading,
  } = useQuery({
    queryKey: ['public-knowledge-collections'],
    queryFn: async () => {
      const res = await client.get('/knowledge/collections/');
      return res.data.results || res.data;
    },
  });

  // Fetch tags
  const { data: tagsData = [] } = useQuery({
    queryKey: ['public-knowledge-tags'],
    queryFn: async () => {
      const res = await client.get('/knowledge/tags/');
      return res.data.results || res.data;
    },
  });

  const sources = sourcesData as KnowledgeSource[];
  const collections = collectionsData as SourceCollection[];

  // Compute stats
  const totalSources = sources.length;
  const totalCollections = collections.length;
  const uniqueDomains = useMemo(() => {
    const domains = new Set(collections.filter((c) => c.domain).map((c) => c.domain));
    return domains.size;
  }, [collections]);

  // Group collections by domain for "By Domain" tab
  const collectionsByDomain = useMemo(() => {
    const grouped: Record<string, SourceCollection[]> = {};
    collections.forEach((col) => {
      const domainKey = col.domain ? `domain-${col.domain}` : 'general';
      if (!grouped[domainKey]) grouped[domainKey] = [];
      grouped[domainKey].push(col);
    });
    return grouped;
  }, [collections]);

  const getTitle = (item: { title: string; title_ar: string }) =>
    isAr && item.title_ar ? item.title_ar : item.title;

  const sourcesStatus = (sourcesError as { response?: { status?: number } } | null)
    ?.response?.status;
  if (sourcesStatus === 403 || sourcesStatus === 401) {
    return (
      <div
        className="min-h-screen flex items-center justify-center bg-gray-50 dark:bg-gray-900 px-4"
        dir={isAr ? 'rtl' : 'ltr'}
      >
        <div className="text-center max-w-md" role="status">
          <Library className="w-16 h-16 mx-auto mb-4 text-gray-300 dark:text-gray-600" />
          <h1 className="text-xl font-semibold text-gray-700 dark:text-gray-200">
            {t('knowledgeLibrary.unavailableTitle')}
          </h1>
          <p className="text-sm text-gray-500 mt-2">
            {t('knowledgeLibrary.unavailableBody')}
          </p>
        </div>
      </div>
    );
  }

  return (
    <>
      <SEO
        title={isAr ? 'مكتبة المعرفة' : 'Knowledge Library'}
        description={
          isAr
            ? 'اكتشف مصادر المعرفة الموثوقة عبر جميع المجالات - كتب، أبحاث، مقالات، ودورات تدريبية'
            : 'Discover trusted knowledge sources across all domains - books, papers, articles, and courses'
        }
        url="/knowledge"
      />

      <div className="min-h-screen bg-gray-50 dark:bg-gray-900">
        {/* Hero Section */}
        <section className="relative overflow-hidden bg-gradient-to-br from-teal-600 via-teal-700 to-cyan-800 dark:from-teal-900 dark:via-teal-950 dark:to-gray-900">
          {/* Background pattern */}
          <div className="absolute inset-0 opacity-10">
            <div
              className="absolute inset-0"
              style={{
                backgroundImage:
                  'radial-gradient(circle at 2px 2px, white 1px, transparent 0)',
                backgroundSize: '32px 32px',
              }}
            />
          </div>

          <div className="container mx-auto px-4 py-16 md:py-24 max-w-7xl relative z-10">
            <motion.div
              initial={{ opacity: 0, y: 20 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ duration: 0.5 }}
              className="text-center"
            >
              <div className="inline-flex items-center gap-2 bg-white/10 backdrop-blur-sm rounded-full px-4 py-2 mb-6">
                <Library className="w-4 h-4 text-white" />
                <span className="text-sm font-medium text-white/90">
                  {isAr ? 'مصادر موثوقة ومراجعة' : 'Curated & Verified Sources'}
                </span>
              </div>

              <h1
                className="text-3xl md:text-5xl font-bold text-white mb-4"
                dir={isAr ? 'rtl' : 'ltr'}
              >
                {isAr ? 'مكتبة المعرفة' : 'Knowledge Library'}
              </h1>
              <p
                className="text-lg md:text-xl text-white/80 max-w-2xl mx-auto mb-10"
                dir={isAr ? 'rtl' : 'ltr'}
              >
                {isAr
                  ? 'اكتشف أفضل المصادر التعليمية الموثوقة التي يعتمد عليها محتوانا'
                  : 'Explore the trusted educational sources that power our content'}
              </p>

              {/* Stats Row */}
              <motion.div
                initial={{ opacity: 0, y: 20 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ duration: 0.5, delay: 0.2 }}
                className="flex flex-wrap justify-center gap-6 md:gap-10"
              >
                <div className="flex flex-col items-center">
                  <div className="text-3xl md:text-4xl font-bold text-white">
                    {sourcesLoading ? '--' : totalSources}
                  </div>
                  <div className="text-sm text-white/70 mt-1">
                    {isAr ? 'مصدر معرفي' : 'Sources'}
                  </div>
                </div>
                <div className="w-px h-12 bg-white/20 hidden md:block" />
                <div className="flex flex-col items-center">
                  <div className="text-3xl md:text-4xl font-bold text-white">
                    {collectionsLoading ? '--' : totalCollections}
                  </div>
                  <div className="text-sm text-white/70 mt-1">
                    {isAr ? 'مجموعة' : 'Collections'}
                  </div>
                </div>
                <div className="w-px h-12 bg-white/20 hidden md:block" />
                <div className="flex flex-col items-center">
                  <div className="text-3xl md:text-4xl font-bold text-white">
                    {collectionsLoading ? '--' : uniqueDomains || '12+'}
                  </div>
                  <div className="text-sm text-white/70 mt-1">
                    {isAr ? 'مجال تخصصي' : 'Domains'}
                  </div>
                </div>
              </motion.div>
            </motion.div>
          </div>
        </section>

        {/* Main Content */}
        <div className="container mx-auto px-4 py-10 max-w-7xl">
          <Tabs defaultValue="sources" className="space-y-6">
            <TabsList className="bg-white dark:bg-gray-800 border border-gray-200 dark:border-gray-700 p-1 rounded-xl">
              <TabsTrigger value="sources" className="rounded-lg">
                <BookOpen className="w-4 h-4 me-2" />
                {isAr ? 'جميع المصادر' : 'All Sources'}
              </TabsTrigger>
              <TabsTrigger value="collections" className="rounded-lg">
                <FolderOpen className="w-4 h-4 me-2" />
                {isAr ? 'المجموعات' : 'Collections'}
              </TabsTrigger>
              <TabsTrigger value="domains" className="rounded-lg">
                <Globe className="w-4 h-4 me-2" />
                {isAr ? 'حسب المجال' : 'By Domain'}
              </TabsTrigger>
            </TabsList>

            {/* ==================== SOURCES TAB ==================== */}
            <TabsContent value="sources">
              {/* Search & Filter Bar */}
              <motion.div
                initial={{ opacity: 0, y: 10 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ duration: 0.3 }}
                className="flex flex-col sm:flex-row gap-3 mb-6"
              >
                <div className="relative flex-1">
                  <Search className="w-4 h-4 absolute start-3 top-3 text-gray-400" />
                  <input
                    type="text"
                    placeholder={isAr ? 'ابحث عن مصادر...' : 'Search sources...'}
                    value={searchTerm}
                    onChange={(e) => setSearchTerm(e.target.value)}
                    className="w-full ps-10 pe-4 py-2.5 border border-gray-200 dark:border-gray-700 rounded-xl text-sm bg-white dark:bg-gray-800 focus:outline-none focus:ring-2 focus:ring-teal-500/50 transition-shadow"
                    dir={isAr ? 'rtl' : 'ltr'}
                  />
                </div>
                <div className="relative">
                  <Filter className="w-4 h-4 absolute start-3 top-3 text-gray-400" />
                  <select
                    value={typeFilter}
                    onChange={(e) => setTypeFilter(e.target.value)}
                    className="ps-10 pe-8 py-2.5 border border-gray-200 dark:border-gray-700 rounded-xl text-sm bg-white dark:bg-gray-800 appearance-none focus:outline-none focus:ring-2 focus:ring-teal-500/50 transition-shadow"
                    dir={isAr ? 'rtl' : 'ltr'}
                  >
                    {SOURCE_TYPES.map((type) => (
                      <option key={type.value} value={type.value}>
                        {isAr ? type.labelAr : type.label}
                      </option>
                    ))}
                  </select>
                </div>
              </motion.div>

              {/* Sources Grid */}
              {sourcesLoading ? (
                <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
                  {Array.from({ length: 6 }).map((_, i) => (
                    <SourceCardSkeleton key={i} />
                  ))}
                </div>
              ) : sources.length === 0 ? (
                <motion.div
                  initial={{ opacity: 0 }}
                  animate={{ opacity: 1 }}
                  className="text-center py-20"
                >
                  <BookOpen className="w-16 h-16 mx-auto mb-4 text-gray-300 dark:text-gray-600" />
                  <p className="text-lg font-medium text-gray-600 dark:text-gray-400">
                    {isAr ? 'لا توجد مصادر مطابقة' : 'No sources found'}
                  </p>
                  <p className="text-sm text-gray-500 mt-1">
                    {isAr
                      ? 'جرب تغيير معايير البحث أو إزالة الفلاتر'
                      : 'Try adjusting your search or removing filters'}
                  </p>
                </motion.div>
              ) : (
                <motion.div
                  variants={containerVariants}
                  initial="hidden"
                  animate="show"
                  className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4"
                >
                  {sources.map((source) => {
                    const TypeIcon = SOURCE_TYPE_ICONS[source.source_type] || FileText;
                    const typeColor =
                      SOURCE_TYPE_COLORS[source.source_type] ||
                      'bg-gray-100 text-gray-700 dark:bg-gray-800 dark:text-gray-300';

                    return (
                      <motion.div key={source.id} variants={itemVariants}>
                        <Card className="h-full hover:shadow-lg transition-shadow duration-300 border-gray-200 dark:border-gray-700">
                          <CardContent className="p-5">
                            {/* Type badge + external link */}
                            <div className="flex items-start justify-between mb-3">
                              <span
                                className={`inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-xs font-medium ${typeColor}`}
                              >
                                <TypeIcon className="w-3 h-3" />
                                {source.source_type_display}
                              </span>
                              {source.url && (
                                <a
                                  href={source.url}
                                  target="_blank"
                                  rel="noopener noreferrer"
                                  className="text-gray-400 hover:text-teal-600 transition-colors"
                                  aria-label={`Open ${source.title} in new tab`}
                                >
                                  <ExternalLink className="w-4 h-4" />
                                </a>
                              )}
                            </div>

                            {/* Title */}
                            <h3
                              className="font-semibold text-gray-900 dark:text-white mb-2 line-clamp-2 leading-snug"
                              dir={isAr ? 'rtl' : 'ltr'}
                            >
                              {getTitle(source)}
                            </h3>

                            {/* Authors */}
                            {source.authors && (
                              <p className="text-sm text-gray-500 dark:text-gray-400 mb-3 line-clamp-1">
                                {source.authors}
                              </p>
                            )}

                            {/* Credibility + Tags */}
                            <div className="flex items-center justify-between mt-auto pt-2">
                              <CredibilityStars level={source.credibility} />
                              {source.tags.length > 0 && (
                                <div className="flex gap-1 flex-wrap justify-end">
                                  {source.tags.slice(0, 2).map((tag) => (
                                    <Badge
                                      key={tag.id}
                                      variant="secondary"
                                      className="text-[10px] px-1.5 py-0"
                                    >
                                      {tag.name}
                                    </Badge>
                                  ))}
                                  {source.tags.length > 2 && (
                                    <Badge
                                      variant="secondary"
                                      className="text-[10px] px-1.5 py-0"
                                    >
                                      +{source.tags.length - 2}
                                    </Badge>
                                  )}
                                </div>
                              )}
                            </div>
                          </CardContent>
                        </Card>
                      </motion.div>
                    );
                  })}
                </motion.div>
              )}

              {/* Result count */}
              {!sourcesLoading && sources.length > 0 && (
                <p className="text-sm text-gray-500 mt-6 text-center">
                  {isAr
                    ? `عرض ${sources.length} مصدر`
                    : `Showing ${sources.length} source${sources.length !== 1 ? 's' : ''}`}
                </p>
              )}
            </TabsContent>

            {/* ==================== COLLECTIONS TAB ==================== */}
            <TabsContent value="collections">
              {collectionsLoading ? (
                <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-5">
                  {Array.from({ length: 6 }).map((_, i) => (
                    <CollectionCardSkeleton key={i} />
                  ))}
                </div>
              ) : collections.length === 0 ? (
                <motion.div
                  initial={{ opacity: 0 }}
                  animate={{ opacity: 1 }}
                  className="text-center py-20"
                >
                  <Library className="w-16 h-16 mx-auto mb-4 text-gray-300 dark:text-gray-600" />
                  <p className="text-lg font-medium text-gray-600 dark:text-gray-400">
                    {isAr ? 'لا توجد مجموعات بعد' : 'No collections yet'}
                  </p>
                </motion.div>
              ) : (
                <motion.div
                  variants={containerVariants}
                  initial="hidden"
                  animate="show"
                  className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-5"
                >
                  {collections.map((col) => (
                    <motion.div key={col.id} variants={itemVariants}>
                      <Card className="h-full hover:shadow-lg transition-all duration-300 border-gray-200 dark:border-gray-700 group">
                        <CardContent className="p-6">
                          <div className="w-10 h-10 rounded-lg bg-gradient-to-br from-teal-500 to-cyan-600 flex items-center justify-center mb-4 group-hover:scale-110 transition-transform">
                            <FolderOpen className="w-5 h-5 text-white" />
                          </div>

                          <h3
                            className="font-semibold text-gray-900 dark:text-white mb-2 line-clamp-2"
                            dir={isAr ? 'rtl' : 'ltr'}
                          >
                            {getTitle(col)}
                          </h3>

                          {col.description && (
                            <p
                              className="text-sm text-gray-500 dark:text-gray-400 mb-4 line-clamp-3"
                              dir={isAr ? 'rtl' : 'ltr'}
                            >
                              {col.description}
                            </p>
                          )}

                          <div className="flex items-center gap-2 mt-auto">
                            <Badge
                              variant="secondary"
                              className="text-xs"
                            >
                              <BookOpen className="w-3 h-3 me-1" />
                              {col.source_count} {isAr ? 'مصدر' : 'sources'}
                            </Badge>
                          </div>
                        </CardContent>
                      </Card>
                    </motion.div>
                  ))}
                </motion.div>
              )}
            </TabsContent>

            {/* ==================== BY DOMAIN TAB ==================== */}
            <TabsContent value="domains">
              {collectionsLoading ? (
                <div className="space-y-8">
                  {Array.from({ length: 3 }).map((_, i) => (
                    <div key={i}>
                      <Skeleton className="w-48 h-6 mb-4" />
                      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
                        {Array.from({ length: 3 }).map((_, j) => (
                          <CollectionCardSkeleton key={j} />
                        ))}
                      </div>
                    </div>
                  ))}
                </div>
              ) : Object.keys(collectionsByDomain).length === 0 ? (
                <motion.div
                  initial={{ opacity: 0 }}
                  animate={{ opacity: 1 }}
                  className="text-center py-20"
                >
                  <Globe className="w-16 h-16 mx-auto mb-4 text-gray-300 dark:text-gray-600" />
                  <p className="text-lg font-medium text-gray-600 dark:text-gray-400">
                    {isAr ? 'لا توجد مجالات بعد' : 'No domains yet'}
                  </p>
                </motion.div>
              ) : (
                <motion.div
                  initial={{ opacity: 0 }}
                  animate={{ opacity: 1 }}
                  transition={{ duration: 0.4 }}
                  className="space-y-10"
                >
                  {Object.entries(collectionsByDomain).map(([domainKey, domainCollections]) => (
                    <div key={domainKey}>
                      <div className="flex items-center gap-3 mb-4">
                        <div className="w-8 h-8 rounded-lg bg-gradient-to-br from-teal-500 to-cyan-600 flex items-center justify-center">
                          <Globe className="w-4 h-4 text-white" />
                        </div>
                        <h2 className="text-lg font-semibold text-gray-900 dark:text-white">
                          {domainKey === 'general'
                            ? isAr
                              ? 'عام'
                              : 'General'
                            : isAr
                            ? `المجال ${domainKey.replace('domain-', '#')}`
                            : `Domain ${domainKey.replace('domain-', '#')}`}
                        </h2>
                        <Badge variant="outline" className="text-xs">
                          {domainCollections.length}{' '}
                          {isAr ? 'مجموعة' : 'collections'}
                        </Badge>
                      </div>

                      <motion.div
                        variants={containerVariants}
                        initial="hidden"
                        animate="show"
                        className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4"
                      >
                        {domainCollections.map((col) => (
                          <motion.div key={col.id} variants={itemVariants}>
                            <Card className="h-full hover:shadow-md transition-shadow duration-300 border-gray-200 dark:border-gray-700">
                              <CardContent className="p-5">
                                <h3
                                  className="font-medium text-gray-900 dark:text-white mb-1 line-clamp-2"
                                  dir={isAr ? 'rtl' : 'ltr'}
                                >
                                  {getTitle(col)}
                                </h3>
                                {col.description && (
                                  <p className="text-sm text-gray-500 dark:text-gray-400 line-clamp-2 mb-3">
                                    {col.description}
                                  </p>
                                )}
                                <Badge variant="secondary" className="text-xs">
                                  <BookOpen className="w-3 h-3 me-1" />
                                  {col.source_count} {isAr ? 'مصدر' : 'sources'}
                                </Badge>
                              </CardContent>
                            </Card>
                          </motion.div>
                        ))}
                      </motion.div>
                    </div>
                  ))}
                </motion.div>
              )}
            </TabsContent>
          </Tabs>
        </div>
      </div>
    </>
  );
}
