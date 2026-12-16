import { useState } from 'react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { useNavigate } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import { motion } from 'framer-motion';
import { toast } from 'sonner';
import { useAuth } from '@/contexts/AuthContext';
import SEO from '@/components/SEO';
import client from '@/api/client';
import { listData } from '@/lib/listData';
import { adminApi } from '@/api/admin';
import { formatPriceDecimal } from '@/lib/money';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs';
import { DirIcon } from '@/components/ui/DirIcon';
import { Bdi } from '@/components/ui/Bdi';
import { fmtNumber } from '@/lib/formatAdmin';
import {
  Package,
  BookOpen,
  Star,
  Eye,
  EyeOff,
  ArrowLeft,
  Loader2,
  ShoppingBag,
  GraduationCap,
  Sparkles,
  Layers,
  DollarSign,
} from 'lucide-react';
import {
  Dialog,
  DialogContent,
  DialogHeader,
  DialogTitle,
  DialogDescription,
  DialogFooter,
} from '@/components/ui/dialog';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select';

// ── Types ──────────────────────────────────────────────────────
interface MarketplaceBundle {
  id: number;
  name: string;
  name_ar: string;
  slug: string;
  description: string;
  bundle_type: string;
  domain_name: string;
  price: string;
  original_price: string;
  discount_percentage: number;
  currency: string;
  is_active: boolean;
  is_featured: boolean;
  is_popular: boolean;
  total_courses: number;
  total_simulations: number;
  total_career_journeys: number;
  purchase_count: number;
  created_at: string;
}

interface CourseBundle {
  id: number;
  title: string;
  title_ar: string;
  description: string;
  domain: string;
  skill_level: string;
  course_count: number;
  estimated_hours: number;
  is_active: boolean;
  is_official: boolean;
  show_on_landing: boolean;
  user_email: string | null;
  created_at: string;
}

// ── Constants ──────────────────────────────────────────────────
const STATUS_COLORS: Record<string, string> = {
  active: 'bg-green-100 text-green-700 border-green-200',
  inactive: 'bg-gray-100 text-gray-700 border-gray-200',
  featured: 'bg-amber-100 text-amber-700 border-amber-200',
  official: 'bg-blue-100 text-blue-700 border-blue-200',
  personal: 'bg-purple-100 text-purple-700 border-purple-200',
};

// ── Helper Components ──────────────────────────────────────────
function StatCard({
  title,
  value,
  icon: Icon,
  color,
}: {
  title: string;
  value: string;
  icon: React.ElementType;
  color: string;
}) {
  return (
    <motion.div
      initial={{ opacity: 0, y: 20 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.3 }}
    >
      <Card>
        <CardContent className="pt-6">
          <div className="flex items-start justify-between">
            <div>
              <p className="text-sm font-medium text-gray-500 dark:text-gray-400">{title}</p>
              <p className="text-2xl font-bold text-gray-900 dark:text-white mt-1"><Bdi>{value}</Bdi></p>
            </div>
            <div className={`p-3 rounded-lg ${color}`}>
              <Icon className="w-5 h-5" />
            </div>
          </div>
        </CardContent>
      </Card>
    </motion.div>
  );
}

function LoadingSkeleton() {
  return (
    <div className="container mx-auto px-4 py-8">
      <div className="animate-pulse">
        <div className="h-8 bg-gray-200 dark:bg-gray-700 rounded w-48 mb-2" />
        <div className="h-4 bg-gray-200 dark:bg-gray-700 rounded w-64 mb-8" />
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4 mb-8">
          {[1, 2, 3, 4].map(i => (
            <div key={i} className="h-24 bg-gray-200 dark:bg-gray-700 rounded-lg" />
          ))}
        </div>
        <div className="h-96 bg-gray-200 dark:bg-gray-700 rounded-lg" />
      </div>
    </div>
  );
}

function EmptyState({ message, icon: Icon }: { message: string; icon: React.ElementType }) {
  return (
    <div className="py-16 text-center">
      <Icon className="w-12 h-12 text-gray-300 dark:text-gray-600 mx-auto mb-4" />
      <p className="text-gray-500 dark:text-gray-400">{message}</p>
    </div>
  );
}

// ── Main Component ─────────────────────────────────────────────
export default function AdminBundles() {
  const navigate = useNavigate();
  const { t, i18n } = useTranslation();
  const { user, isLoading: authLoading } = useAuth();
  const queryClient = useQueryClient();
  const lang = i18n.language;
  // Static t() calls on purpose, so the key test and the gate can see every key.
  const bundleTypeLabel = (value: string) => {
    if (value === 'course_pack') return t('adminBundles.bundleTypes.course_pack');
    if (value === 'simulation_pack') return t('adminBundles.bundleTypes.simulation_pack');
    if (value === 'career_bundle') return t('adminBundles.bundleTypes.career_bundle');
    if (value === 'complete_pack') return t('adminBundles.bundleTypes.complete_pack');
    return value;
  };
  // A 403 means the staff member lacks the pricing permission: say who can act.
  const refused = (err: any) => {
    if (err?.response?.status !== 403) return false;
    toast.error(t('admin.bundles.pricingPermissionNeeded', 'You need the pricing permission to change prices.'));
    return true;
  };

  const isAdmin = user?.is_staff || user?.is_superuser;

  // ── Queries ────────────────────────────────────────────────
  const { data: marketplaceBundles = [], isLoading: mpLoading } = useQuery({
    queryKey: ['admin-marketplace-bundles'],
    queryFn: async () => {
      const res = await client.get<unknown>('/bundles/admin/bundles/');
      return listData<MarketplaceBundle>(res.data);
    },
    enabled: !!isAdmin,
  });

  const { data: courseBundles = [], isLoading: cbLoading } = useQuery({
    queryKey: ['admin-course-bundles'],
    queryFn: async () => {
      const res = await client.get<unknown>('/admin/course-bundles/');
      return listData<CourseBundle>(res.data);
    },
    enabled: !!isAdmin,
  });

  // ── Mutations ──────────────────────────────────────────────
  const toggleActiveMutation = useMutation({
    mutationFn: (slug: string) =>
      client.post(`/bundles/admin/bundles/${slug}/toggle-active/`),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['admin-marketplace-bundles'] });
      toast.success(t('adminBundles.toast.statusUpdated'));
    },
    onError: (err: any) => {
      if (refused(err)) return;
      toast.error(t('adminBundles.toast.statusFailed'));
    },
  });

  const toggleFeaturedMutation = useMutation({
    mutationFn: (slug: string) =>
      client.post(`/bundles/admin/bundles/${slug}/toggle-featured/`),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['admin-marketplace-bundles'] });
      toast.success(t('adminBundles.toast.featuredUpdated'));
    },
    onError: (err: any) => {
      if (refused(err)) return;
      toast.error(t('adminBundles.toast.updateFailed'));
    },
  });

  const toggleCourseBundleActiveMutation = useMutation({
    mutationFn: ({ id, is_active }: { id: number; is_active: boolean }) =>
      adminApi.courseBundles.setActive(id, is_active),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['admin-course-bundles'] });
      toast.success(t('adminBundles.toast.courseBundleUpdated'));
    },
    onError: (err: any) => {
      if (refused(err)) return;
      toast.error(t('adminBundles.toast.updateFailed'));
    },
  });

  // ── Pricing Edit State ──────────────────────────────────────
  const [pricingDialogOpen, setPricingDialogOpen] = useState(false);
  const [editingBundle, setEditingBundle] = useState<MarketplaceBundle | null>(null);
  const [pricingForm, setPricingForm] = useState({
    pricing_type: 'paid' as 'free' | 'paid',
    price: '',
    currency: 'EGP' as 'EGP' | 'USD',
  });

  const openPricingDialog = (bundle: MarketplaceBundle) => {
    setEditingBundle(bundle);
    setPricingForm({
      pricing_type: parseFloat(bundle.price) === 0 ? 'free' : 'paid',
      price: bundle.price,
      currency: (bundle.currency as 'EGP' | 'USD') || 'EGP',
    });
    setPricingDialogOpen(true);
  };

  const updatePricingMutation = useMutation({
    mutationFn: ({ id, data }: { id: number; data: { pricing_type: string; price: string; currency: string } }) =>
      client.patch(`/courses/pricing/bundles/${id}/update_pricing/`, data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['admin-marketplace-bundles'] });
      setPricingDialogOpen(false);
      setEditingBundle(null);
      toast.success(t('adminBundles.toast.pricingUpdated'));
    },
    onError: (err: any) => {
      if (refused(err)) return;
      toast.error(t('adminBundles.toast.pricingFailed'));
    },
  });

  const handlePricingSubmit = () => {
    if (!editingBundle) return;
    updatePricingMutation.mutate({
      id: editingBundle.id,
      data: {
        pricing_type: pricingForm.pricing_type,
        price: pricingForm.pricing_type === 'free' ? '0' : pricingForm.price,
        currency: pricingForm.currency,
      },
    });
  };

  // ── Auth Guard ─────────────────────────────────────────────
  if (authLoading) return <LoadingSkeleton />;
  if (!isAdmin) {
    navigate('/');
    return null;
  }

  // ── Stats ──────────────────────────────────────────────────
  const mpActive = marketplaceBundles.filter(b => b.is_active).length;
  const mpFeatured = marketplaceBundles.filter(b => b.is_featured).length;
  const cbOfficial = courseBundles.filter(b => b.is_official).length;
  const cbPersonal = courseBundles.filter(b => !b.is_official).length;

  return (
    <div className="container mx-auto px-4 py-8">
      <SEO
        title={t('adminBundles.title')}
        description={t('adminBundles.seoDescription')}
        url="/admin/bundles"
      />

      {/* Header */}
      <motion.div
        initial={{ opacity: 0, y: -20 }}
        animate={{ opacity: 1, y: 0 }}
        className="mb-8"
      >
        <button
          onClick={() => navigate('/admin')}
          className="flex items-center gap-2 text-gray-500 hover:text-gray-700 dark:text-gray-400 dark:hover:text-gray-200 mb-4 transition-colors"
        >
          <DirIcon><ArrowLeft className="w-4 h-4" /></DirIcon>
          {t('adminBundles.back')}
        </button>
        <h1 className="text-3xl font-bold text-gray-900 dark:text-white flex items-center gap-3">
          <Package className="w-8 h-8 text-indigo-500" />
          {t('adminBundles.title')}
        </h1>
        <p className="text-gray-500 dark:text-gray-400 mt-1">
          {t('adminBundles.subtitle')}
        </p>
      </motion.div>

      {/* Stats Grid */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4 mb-8">
        <StatCard
          title={t('adminBundles.stats.marketplace')}
          value={fmtNumber(marketplaceBundles.length, lang)}
          icon={ShoppingBag}
          color="bg-indigo-50 text-indigo-600 dark:bg-indigo-900/30 dark:text-indigo-400"
        />
        <StatCard
          title={t('adminBundles.stats.activeFeatured')}
          value={fmtNumber(mpActive, lang)}
          icon={Star}
          color="bg-amber-50 text-amber-600 dark:bg-amber-900/30 dark:text-amber-400"
        />
        <StatCard
          title={t('adminBundles.stats.official')}
          value={fmtNumber(cbOfficial, lang)}
          icon={GraduationCap}
          color="bg-blue-50 text-blue-600 dark:bg-blue-900/30 dark:text-blue-400"
        />
        <StatCard
          title={t('adminBundles.stats.personal')}
          value={fmtNumber(cbPersonal, lang)}
          icon={Sparkles}
          color="bg-purple-50 text-purple-600 dark:bg-purple-900/30 dark:text-purple-400"
        />
      </div>

      {/* Main Content */}
      <Tabs defaultValue="marketplace" className="space-y-4">
        <TabsList>
          <TabsTrigger value="marketplace" className="flex items-center gap-2">
            <ShoppingBag className="w-4 h-4" />
            {t('adminBundles.tabs.marketplace')}
            <Badge variant="secondary" className="ms-1"><Bdi>{fmtNumber(marketplaceBundles.length, lang)}</Bdi></Badge>
          </TabsTrigger>
          <TabsTrigger value="course-bundles" className="flex items-center gap-2">
            <GraduationCap className="w-4 h-4" />
            {t('adminBundles.tabs.courseBundles')}
            <Badge variant="secondary" className="ms-1"><Bdi>{fmtNumber(courseBundles.length, lang)}</Bdi></Badge>
          </TabsTrigger>
        </TabsList>

        {/* ── Marketplace Bundles Tab ───────────────────────── */}
        <TabsContent value="marketplace">
          <motion.div initial={{ opacity: 0 }} animate={{ opacity: 1 }}>
            <Card>
              <CardHeader>
                <CardTitle className="flex items-center gap-2">
                  <ShoppingBag className="w-5 h-5" />
                  {t('adminBundles.marketplace.title')}
                </CardTitle>
                <p className="text-sm text-gray-500 dark:text-gray-400">
                  {t('adminBundles.marketplace.subtitle')}
                </p>
              </CardHeader>
              <CardContent>
                {mpLoading ? (
                  <div className="flex justify-center py-12">
                    <Loader2 className="w-6 h-6 animate-spin text-gray-400" />
                  </div>
                ) : marketplaceBundles.length === 0 ? (
                  <EmptyState
                    message={t('adminBundles.marketplace.empty')}
                    icon={Package}
                  />
                ) : (
                  <div className="overflow-x-auto">
                    <table className="w-full text-sm">
                      <thead>
                        <tr className="border-b border-gray-200 dark:border-gray-700">
                          <th className="text-start py-3 px-2 font-medium text-gray-500 dark:text-gray-400">
                            {t('adminBundles.cols.name')}
                          </th>
                          <th className="text-start py-3 px-2 font-medium text-gray-500 dark:text-gray-400">
                            {t('adminBundles.cols.type')}
                          </th>
                          <th className="text-start py-3 px-2 font-medium text-gray-500 dark:text-gray-400">
                            {t('adminBundles.cols.content')}
                          </th>
                          <th className="text-start py-3 px-2 font-medium text-gray-500 dark:text-gray-400">
                            {t('adminBundles.cols.price')}
                          </th>
                          <th className="text-start py-3 px-2 font-medium text-gray-500 dark:text-gray-400">
                            {t('adminBundles.cols.purchases')}
                          </th>
                          <th className="text-start py-3 px-2 font-medium text-gray-500 dark:text-gray-400">
                            {t('adminBundles.cols.status')}
                          </th>
                          <th className="text-start py-3 px-2 font-medium text-gray-500 dark:text-gray-400">
                            {t('adminBundles.cols.actions')}
                          </th>
                        </tr>
                      </thead>
                      <tbody>
                        {marketplaceBundles.map(bundle => (
                          <motion.tr
                            key={bundle.id}
                            initial={{ opacity: 0 }}
                            animate={{ opacity: 1 }}
                            className="border-b border-gray-100 dark:border-gray-800 hover:bg-gray-50 dark:hover:bg-gray-800/50"
                          >
                            <td className="py-3 px-2">
                              <div>
                                <p className="font-medium text-gray-900 dark:text-white">
                                  <Bdi>{lang === 'ar' ? bundle.name_ar || bundle.name : bundle.name}</Bdi>
                                </p>
                                <p className="text-xs text-gray-400"><Bdi dir="ltr">{bundle.slug}</Bdi></p>
                              </div>
                            </td>
                            <td className="py-3 px-2">
                              <Badge variant="outline" className="text-xs">
                                {bundleTypeLabel(bundle.bundle_type)}
                              </Badge>
                            </td>
                            <td className="py-3 px-2">
                              <div className="flex gap-2 text-xs text-gray-500">
                                {bundle.total_courses > 0 && (
                                  <span className="flex items-center gap-1">
                                    <BookOpen className="w-3 h-3" /> <Bdi>{fmtNumber(bundle.total_courses, lang)}</Bdi>
                                  </span>
                                )}
                                {bundle.total_simulations > 0 && (
                                  <span className="flex items-center gap-1">
                                    <Layers className="w-3 h-3" /> <Bdi>{fmtNumber(bundle.total_simulations, lang)}</Bdi>
                                  </span>
                                )}
                              </div>
                            </td>
                            <td className="py-3 px-2">
                              <span className="font-medium">
                                <Bdi>{formatPriceDecimal(bundle.price, bundle.currency, lang)}</Bdi>
                              </span>
                              {bundle.discount_percentage > 0 && (
                                <Badge className="ms-1 bg-red-100 text-red-700 text-xs">
                                  <Bdi dir="ltr">{`-${fmtNumber(bundle.discount_percentage, lang)}%`}</Bdi>
                                </Badge>
                              )}
                            </td>
                            <td className="py-3 px-2 text-gray-600 dark:text-gray-300">
                              <Bdi>{fmtNumber(bundle.purchase_count, lang)}</Bdi>
                            </td>
                            <td className="py-3 px-2">
                              <div className="flex gap-1 flex-wrap">
                                <Badge className={`text-xs ${bundle.is_active ? STATUS_COLORS.active : STATUS_COLORS.inactive}`}>
                                  {bundle.is_active ? t('adminBundles.status.active') : t('adminBundles.status.inactive')}
                                </Badge>
                                {bundle.is_featured && (
                                  <Badge className={`text-xs ${STATUS_COLORS.featured}`}>
                                    {t('adminBundles.status.featured')}
                                  </Badge>
                                )}
                              </div>
                            </td>
                            <td className="py-3 px-2">
                              <div className="flex gap-1">
                                <button
                                  onClick={() => openPricingDialog(bundle)}
                                  className="p-1.5 rounded-md hover:bg-gray-100 dark:hover:bg-gray-700 transition-colors"
                                  title={t('adminBundles.actions.editPricing')}
                                  aria-label={t('adminBundles.actions.editPricing')}
                                >
                                  <DollarSign className="w-4 h-4 text-green-600" />
                                </button>
                                <button
                                  onClick={() => toggleActiveMutation.mutate(bundle.slug)}
                                  className="p-1.5 rounded-md hover:bg-gray-100 dark:hover:bg-gray-700 transition-colors"
                                  title={bundle.is_active ? t('adminBundles.actions.deactivate') : t('adminBundles.actions.activate')}
                                aria-label={bundle.is_active ? t('adminBundles.actions.deactivate') : t('adminBundles.actions.activate')}
                                >
                                  {bundle.is_active ? (
                                    <EyeOff className="w-4 h-4 text-gray-500" />
                                  ) : (
                                    <Eye className="w-4 h-4 text-gray-500" />
                                  )}
                                </button>
                                <button
                                  onClick={() => toggleFeaturedMutation.mutate(bundle.slug)}
                                  className="p-1.5 rounded-md hover:bg-gray-100 dark:hover:bg-gray-700 transition-colors"
                                  title={bundle.is_featured ? t('adminBundles.actions.unfeature') : t('adminBundles.actions.feature')}
                                  aria-label={bundle.is_featured ? t('adminBundles.actions.unfeature') : t('adminBundles.actions.feature')}
                                >
                                  <Star className={`w-4 h-4 ${bundle.is_featured ? 'text-amber-500 fill-amber-500' : 'text-gray-400'}`} />
                                </button>
                              </div>
                            </td>
                          </motion.tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                )}
              </CardContent>
            </Card>
          </motion.div>
        </TabsContent>

        {/* ── Course Bundles Tab ────────────────────────────── */}
        <TabsContent value="course-bundles">
          <motion.div initial={{ opacity: 0 }} animate={{ opacity: 1 }}>
            <Card>
              <CardHeader>
                <CardTitle className="flex items-center gap-2">
                  <GraduationCap className="w-5 h-5" />
                  {t('adminBundles.course.title')}
                </CardTitle>
                <p className="text-sm text-gray-500 dark:text-gray-400">
                  {t('adminBundles.course.subtitle')}
                </p>
              </CardHeader>
              <CardContent>
                {cbLoading ? (
                  <div className="flex justify-center py-12">
                    <Loader2 className="w-6 h-6 animate-spin text-gray-400" />
                  </div>
                ) : courseBundles.length === 0 ? (
                  <EmptyState
                    message={t('adminBundles.course.empty')}
                    icon={GraduationCap}
                  />
                ) : (
                  <div className="overflow-x-auto">
                    <table className="w-full text-sm">
                      <thead>
                        <tr className="border-b border-gray-200 dark:border-gray-700">
                          <th className="text-start py-3 px-2 font-medium text-gray-500 dark:text-gray-400">
                            {t('adminBundles.cols.title')}
                          </th>
                          <th className="text-start py-3 px-2 font-medium text-gray-500 dark:text-gray-400">
                            {t('adminBundles.cols.source')}
                          </th>
                          <th className="text-start py-3 px-2 font-medium text-gray-500 dark:text-gray-400">
                            {t('adminBundles.cols.domain')}
                          </th>
                          <th className="text-start py-3 px-2 font-medium text-gray-500 dark:text-gray-400">
                            {t('adminBundles.cols.courses')}
                          </th>
                          <th className="text-start py-3 px-2 font-medium text-gray-500 dark:text-gray-400">
                            {t('adminBundles.cols.level')}
                          </th>
                          <th className="text-start py-3 px-2 font-medium text-gray-500 dark:text-gray-400">
                            {t('adminBundles.cols.status')}
                          </th>
                          <th className="text-start py-3 px-2 font-medium text-gray-500 dark:text-gray-400">
                            {t('adminBundles.cols.actions')}
                          </th>
                        </tr>
                      </thead>
                      <tbody>
                        {courseBundles.map(bundle => (
                          <motion.tr
                            key={bundle.id}
                            initial={{ opacity: 0 }}
                            animate={{ opacity: 1 }}
                            className="border-b border-gray-100 dark:border-gray-800 hover:bg-gray-50 dark:hover:bg-gray-800/50"
                          >
                            <td className="py-3 px-2">
                              <div>
                                <p className="font-medium text-gray-900 dark:text-white">
                                  <Bdi>{lang === 'ar' ? bundle.title_ar || bundle.title : bundle.title}</Bdi>
                                </p>
                                {bundle.user_email && (
                                  <p className="text-xs text-gray-400"><Bdi dir="ltr">{bundle.user_email}</Bdi></p>
                                )}
                              </div>
                            </td>
                            <td className="py-3 px-2">
                              <Badge className={`text-xs ${bundle.is_official ? STATUS_COLORS.official : STATUS_COLORS.personal}`}>
                                {bundle.is_official
                                  ? t('adminBundles.status.official')
                                  : t('adminBundles.status.masar')}
                              </Badge>
                            </td>
                            <td className="py-3 px-2 text-gray-600 dark:text-gray-300">
                              <Bdi>{bundle.domain || '—'}</Bdi>
                            </td>
                            <td className="py-3 px-2">
                              <span className="flex items-center gap-1 text-gray-600 dark:text-gray-300">
                                <BookOpen className="w-3 h-3" /> <Bdi>{fmtNumber(bundle.course_count, lang)}</Bdi>
                              </span>
                            </td>
                            <td className="py-3 px-2 text-gray-600 dark:text-gray-300">
                              <Bdi>{bundle.skill_level || '—'}</Bdi>
                            </td>
                            <td className="py-3 px-2">
                              <Badge className={`text-xs ${bundle.is_active ? STATUS_COLORS.active : STATUS_COLORS.inactive}`}>
                                {bundle.is_active ? t('adminBundles.status.active') : t('adminBundles.status.inactive')}
                              </Badge>
                              {bundle.show_on_landing && (
                                <Badge className="text-xs ms-1 bg-blue-50 text-blue-700 border-blue-200">
                                  {t('adminBundles.status.landing')}
                                </Badge>
                              )}
                            </td>
                            <td className="py-3 px-2">
                              <button
                                onClick={() =>
                                  toggleCourseBundleActiveMutation.mutate({
                                    id: bundle.id,
                                    is_active: !bundle.is_active,
                                  })
                                }
                                className="p-1.5 rounded-md hover:bg-gray-100 dark:hover:bg-gray-700 transition-colors"
                                title={bundle.is_active ? t('adminBundles.actions.deactivate') : t('adminBundles.actions.activate')}
                                aria-label={bundle.is_active ? t('adminBundles.actions.deactivate') : t('adminBundles.actions.activate')}
                              >
                                {bundle.is_active ? (
                                  <EyeOff className="w-4 h-4 text-gray-500" />
                                ) : (
                                  <Eye className="w-4 h-4 text-gray-500" />
                                )}
                              </button>
                            </td>
                          </motion.tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                )}
              </CardContent>
            </Card>
          </motion.div>
        </TabsContent>
      </Tabs>

      {/* ── Pricing Edit Dialog ──────────────────────────────── */}
      <Dialog open={pricingDialogOpen} onOpenChange={setPricingDialogOpen}>
        <DialogContent className="sm:max-w-md">
          <DialogHeader>
            <DialogTitle className="flex items-center gap-2">
              <DollarSign className="w-5 h-5 text-green-600" />
              {t('adminBundles.actions.editPricing')}
            </DialogTitle>
            <DialogDescription>
              {editingBundle && <Bdi>{lang === 'ar' ? editingBundle.name_ar || editingBundle.name : editingBundle.name}</Bdi>}
            </DialogDescription>
          </DialogHeader>
          <div className="space-y-4 py-2">
            <div className="space-y-2">
              <Label>{t('adminBundles.pricing.type')}</Label>
              <Select
                value={pricingForm.pricing_type}
                onValueChange={(v) => setPricingForm(f => ({ ...f, pricing_type: v as 'free' | 'paid' }))}
              >
                <SelectTrigger>
                  <SelectValue />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="free">{t('adminBundles.pricing.free')}</SelectItem>
                  <SelectItem value="paid">{t('adminBundles.pricing.paid')}</SelectItem>
                </SelectContent>
              </Select>
            </div>
            {pricingForm.pricing_type === 'paid' && (
              <>
                <div className="space-y-2">
                  <Label>{t('adminBundles.pricing.price')}</Label>
                  <Input
                    type="number"
                    min="0"
                    step="0.01"
                    value={pricingForm.price}
                    onChange={(e) => setPricingForm(f => ({ ...f, price: e.target.value }))}
                    dir="ltr"
                    placeholder="0.00"
                  />
                </div>
                <div className="space-y-2">
                  <Label>{t('adminBundles.pricing.currency')}</Label>
                  <Select
                    value={pricingForm.currency}
                    onValueChange={(v) => setPricingForm(f => ({ ...f, currency: v as 'EGP' | 'USD' }))}
                  >
                    <SelectTrigger>
                      <SelectValue />
                    </SelectTrigger>
                    <SelectContent>
                      <SelectItem value="EGP">{t('adminBundles.pricing.egp')}</SelectItem>
                      <SelectItem value="USD">{t('adminBundles.pricing.usd')}</SelectItem>
                    </SelectContent>
                  </Select>
                </div>
              </>
            )}
          </div>
          <DialogFooter>
            <button
              onClick={() => setPricingDialogOpen(false)}
              className="px-4 py-2 text-sm text-gray-600 dark:text-gray-400 hover:text-gray-800 dark:hover:text-gray-200 transition-colors"
            >
              {t('adminBundles.pricing.cancel')}
            </button>
            <button
              onClick={handlePricingSubmit}
              disabled={updatePricingMutation.isPending}
              className="px-4 py-2 text-sm bg-green-600 text-white rounded-md hover:bg-green-700 disabled:opacity-50 flex items-center gap-2 transition-colors"
            >
              {updatePricingMutation.isPending && <Loader2 className="w-4 h-4 animate-spin" />}
              {t('adminBundles.pricing.save')}
            </button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </div>
  );
}
