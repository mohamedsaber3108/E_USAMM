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
const BUNDLE_TYPE_LABELS: Record<string, string> = {
  course_pack: 'Course Pack',
  simulation_pack: 'Simulation Pack',
  career_bundle: 'Career Bundle',
  complete_pack: 'Complete Pack',
};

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
  value: number;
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
              <p className="text-2xl font-bold text-gray-900 dark:text-white mt-1">{value}</p>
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
  const isAr = i18n.language === 'ar';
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
      toast.success(isAr ? 'تم تحديث حالة الحزمة' : 'Bundle status updated');
    },
    onError: (err: any) => {
      if (refused(err)) return;
      toast.error(isAr ? 'فشل تحديث الحالة' : 'Failed to update status');
    },
  });

  const toggleFeaturedMutation = useMutation({
    mutationFn: (slug: string) =>
      client.post(`/bundles/admin/bundles/${slug}/toggle-featured/`),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['admin-marketplace-bundles'] });
      toast.success(isAr ? 'تم تحديث التمييز' : 'Featured status updated');
    },
    onError: (err: any) => {
      if (refused(err)) return;
      toast.error(isAr ? 'فشل التحديث' : 'Failed to update');
    },
  });

  const toggleCourseBundleActiveMutation = useMutation({
    mutationFn: ({ id, is_active }: { id: number; is_active: boolean }) =>
      adminApi.courseBundles.setActive(id, is_active),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['admin-course-bundles'] });
      toast.success(isAr ? 'تم تحديث حالة المجموعة' : 'Course bundle status updated');
    },
    onError: (err: any) => {
      if (refused(err)) return;
      toast.error(isAr ? 'فشل التحديث' : 'Failed to update');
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
      toast.success(isAr ? 'تم تحديث التسعير بنجاح' : 'Pricing updated successfully');
    },
    onError: (err: any) => {
      if (refused(err)) return;
      toast.error(isAr ? 'فشل تحديث التسعير' : 'Failed to update pricing');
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
        title={isAr ? 'إدارة الحزم' : 'Bundle Management'}
        description={isAr ? 'إدارة حزم المنصة' : 'Manage platform bundles'}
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
          <ArrowLeft className="w-4 h-4" />
          {isAr ? 'لوحة التحكم' : 'Dashboard'}
        </button>
        <h1 className="text-3xl font-bold text-gray-900 dark:text-white flex items-center gap-3">
          <Package className="w-8 h-8 text-indigo-500" />
          {isAr ? 'إدارة الحزم' : 'Bundle Management'}
        </h1>
        <p className="text-gray-500 dark:text-gray-400 mt-1">
          {isAr
            ? 'إدارة حزم السوق ومجموعات الدورات من نظامين مختلفين'
            : 'Manage marketplace bundles and course bundles from two separate systems'}
        </p>
      </motion.div>

      {/* Stats Grid */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4 mb-8">
        <StatCard
          title={isAr ? 'حزم السوق' : 'Marketplace Bundles'}
          value={marketplaceBundles.length}
          icon={ShoppingBag}
          color="bg-indigo-50 text-indigo-600 dark:bg-indigo-900/30 dark:text-indigo-400"
        />
        <StatCard
          title={isAr ? 'نشطة / مميزة' : 'Active / Featured'}
          value={mpActive}
          icon={Star}
          color="bg-amber-50 text-amber-600 dark:bg-amber-900/30 dark:text-amber-400"
        />
        <StatCard
          title={isAr ? 'مجموعات رسمية' : 'Official Course Bundles'}
          value={cbOfficial}
          icon={GraduationCap}
          color="bg-blue-50 text-blue-600 dark:bg-blue-900/30 dark:text-blue-400"
        />
        <StatCard
          title={isAr ? 'مجموعات شخصية (مسار)' : 'Personal (Masar AI)'}
          value={cbPersonal}
          icon={Sparkles}
          color="bg-purple-50 text-purple-600 dark:bg-purple-900/30 dark:text-purple-400"
        />
      </div>

      {/* Main Content */}
      <Tabs defaultValue="marketplace" className="space-y-4">
        <TabsList>
          <TabsTrigger value="marketplace" className="flex items-center gap-2">
            <ShoppingBag className="w-4 h-4" />
            {isAr ? 'حزم السوق' : 'Marketplace Bundles'}
            <Badge variant="secondary" className="ms-1">{marketplaceBundles.length}</Badge>
          </TabsTrigger>
          <TabsTrigger value="course-bundles" className="flex items-center gap-2">
            <GraduationCap className="w-4 h-4" />
            {isAr ? 'مجموعات الدورات' : 'Course Bundles'}
            <Badge variant="secondary" className="ms-1">{courseBundles.length}</Badge>
          </TabsTrigger>
        </TabsList>

        {/* ── Marketplace Bundles Tab ───────────────────────── */}
        <TabsContent value="marketplace">
          <motion.div initial={{ opacity: 0 }} animate={{ opacity: 1 }}>
            <Card>
              <CardHeader>
                <CardTitle className="flex items-center gap-2">
                  <ShoppingBag className="w-5 h-5" />
                  {isAr ? 'حزم السوق (bundles.Bundle)' : 'Marketplace Bundles (bundles.Bundle)'}
                </CardTitle>
                <p className="text-sm text-gray-500 dark:text-gray-400">
                  {isAr
                    ? 'حزم تجارية تحتوي على دورات ومحاكاة ورحلات مهنية مع أسعار وخصومات'
                    : 'Commercial bundles with courses, simulations & career journeys — pricing, discounts & promotions'}
                </p>
              </CardHeader>
              <CardContent>
                {mpLoading ? (
                  <div className="flex justify-center py-12">
                    <Loader2 className="w-6 h-6 animate-spin text-gray-400" />
                  </div>
                ) : marketplaceBundles.length === 0 ? (
                  <EmptyState
                    message={isAr ? 'لا توجد حزم في السوق بعد' : 'No marketplace bundles yet'}
                    icon={Package}
                  />
                ) : (
                  <div className="overflow-x-auto">
                    <table className="w-full text-sm">
                      <thead>
                        <tr className="border-b border-gray-200 dark:border-gray-700">
                          <th className="text-start py-3 px-2 font-medium text-gray-500 dark:text-gray-400">
                            {isAr ? 'الاسم' : 'Name'}
                          </th>
                          <th className="text-start py-3 px-2 font-medium text-gray-500 dark:text-gray-400">
                            {isAr ? 'النوع' : 'Type'}
                          </th>
                          <th className="text-start py-3 px-2 font-medium text-gray-500 dark:text-gray-400">
                            {isAr ? 'المحتوى' : 'Content'}
                          </th>
                          <th className="text-start py-3 px-2 font-medium text-gray-500 dark:text-gray-400">
                            {isAr ? 'السعر' : 'Price'}
                          </th>
                          <th className="text-start py-3 px-2 font-medium text-gray-500 dark:text-gray-400">
                            {isAr ? 'المشتريات' : 'Purchases'}
                          </th>
                          <th className="text-start py-3 px-2 font-medium text-gray-500 dark:text-gray-400">
                            {isAr ? 'الحالة' : 'Status'}
                          </th>
                          <th className="text-start py-3 px-2 font-medium text-gray-500 dark:text-gray-400">
                            {isAr ? 'إجراءات' : 'Actions'}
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
                                  {isAr ? bundle.name_ar || bundle.name : bundle.name}
                                </p>
                                <p className="text-xs text-gray-400">{bundle.slug}</p>
                              </div>
                            </td>
                            <td className="py-3 px-2">
                              <Badge variant="outline" className="text-xs">
                                {BUNDLE_TYPE_LABELS[bundle.bundle_type] || bundle.bundle_type}
                              </Badge>
                            </td>
                            <td className="py-3 px-2">
                              <div className="flex gap-2 text-xs text-gray-500">
                                {bundle.total_courses > 0 && (
                                  <span className="flex items-center gap-1">
                                    <BookOpen className="w-3 h-3" /> {bundle.total_courses}
                                  </span>
                                )}
                                {bundle.total_simulations > 0 && (
                                  <span className="flex items-center gap-1">
                                    <Layers className="w-3 h-3" /> {bundle.total_simulations}
                                  </span>
                                )}
                              </div>
                            </td>
                            <td className="py-3 px-2">
                              <span className="font-medium">
                                {formatPriceDecimal(bundle.price, bundle.currency, i18n.language)}
                              </span>
                              {bundle.discount_percentage > 0 && (
                                <Badge className="ms-1 bg-red-100 text-red-700 text-xs">
                                  -{bundle.discount_percentage}%
                                </Badge>
                              )}
                            </td>
                            <td className="py-3 px-2 text-gray-600 dark:text-gray-300">
                              {bundle.purchase_count}
                            </td>
                            <td className="py-3 px-2">
                              <div className="flex gap-1 flex-wrap">
                                <Badge className={`text-xs ${bundle.is_active ? STATUS_COLORS.active : STATUS_COLORS.inactive}`}>
                                  {bundle.is_active ? (isAr ? 'نشط' : 'Active') : (isAr ? 'معطل' : 'Inactive')}
                                </Badge>
                                {bundle.is_featured && (
                                  <Badge className={`text-xs ${STATUS_COLORS.featured}`}>
                                    {isAr ? 'مميز' : 'Featured'}
                                  </Badge>
                                )}
                              </div>
                            </td>
                            <td className="py-3 px-2">
                              <div className="flex gap-1">
                                <button
                                  onClick={() => openPricingDialog(bundle)}
                                  className="p-1.5 rounded-md hover:bg-gray-100 dark:hover:bg-gray-700 transition-colors"
                                  title={isAr ? 'تعديل التسعير' : 'Edit Pricing'}
                                >
                                  <DollarSign className="w-4 h-4 text-green-600" />
                                </button>
                                <button
                                  onClick={() => toggleActiveMutation.mutate(bundle.slug)}
                                  className="p-1.5 rounded-md hover:bg-gray-100 dark:hover:bg-gray-700 transition-colors"
                                  title={bundle.is_active ? 'Deactivate' : 'Activate'}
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
                                  title={bundle.is_featured ? 'Unfeature' : 'Feature'}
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
                  {isAr ? 'مجموعات الدورات (courses.CourseBundle)' : 'Course Bundles (courses.CourseBundle)'}
                </CardTitle>
                <p className="text-sm text-gray-500 dark:text-gray-400">
                  {isAr
                    ? 'مجموعات دورات ينشئها نظام مسار الذكي أو يتم إنشاؤها يدويًا — دورات فقط بدون محاكاة'
                    : 'AI-generated or curated course groupings by Masar — courses only, no simulations'}
                </p>
              </CardHeader>
              <CardContent>
                {cbLoading ? (
                  <div className="flex justify-center py-12">
                    <Loader2 className="w-6 h-6 animate-spin text-gray-400" />
                  </div>
                ) : courseBundles.length === 0 ? (
                  <EmptyState
                    message={isAr ? 'لا توجد مجموعات دورات بعد' : 'No course bundles yet'}
                    icon={GraduationCap}
                  />
                ) : (
                  <div className="overflow-x-auto">
                    <table className="w-full text-sm">
                      <thead>
                        <tr className="border-b border-gray-200 dark:border-gray-700">
                          <th className="text-start py-3 px-2 font-medium text-gray-500 dark:text-gray-400">
                            {isAr ? 'العنوان' : 'Title'}
                          </th>
                          <th className="text-start py-3 px-2 font-medium text-gray-500 dark:text-gray-400">
                            {isAr ? 'المصدر' : 'Source'}
                          </th>
                          <th className="text-start py-3 px-2 font-medium text-gray-500 dark:text-gray-400">
                            {isAr ? 'المجال' : 'Domain'}
                          </th>
                          <th className="text-start py-3 px-2 font-medium text-gray-500 dark:text-gray-400">
                            {isAr ? 'الدورات' : 'Courses'}
                          </th>
                          <th className="text-start py-3 px-2 font-medium text-gray-500 dark:text-gray-400">
                            {isAr ? 'المستوى' : 'Level'}
                          </th>
                          <th className="text-start py-3 px-2 font-medium text-gray-500 dark:text-gray-400">
                            {isAr ? 'الحالة' : 'Status'}
                          </th>
                          <th className="text-start py-3 px-2 font-medium text-gray-500 dark:text-gray-400">
                            {isAr ? 'إجراءات' : 'Actions'}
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
                                  {isAr ? bundle.title_ar || bundle.title : bundle.title}
                                </p>
                                {bundle.user_email && (
                                  <p className="text-xs text-gray-400">{bundle.user_email}</p>
                                )}
                              </div>
                            </td>
                            <td className="py-3 px-2">
                              <Badge className={`text-xs ${bundle.is_official ? STATUS_COLORS.official : STATUS_COLORS.personal}`}>
                                {bundle.is_official
                                  ? (isAr ? 'رسمي' : 'Official')
                                  : (isAr ? 'مسار AI' : 'Masar AI')}
                              </Badge>
                            </td>
                            <td className="py-3 px-2 text-gray-600 dark:text-gray-300">
                              {bundle.domain || '—'}
                            </td>
                            <td className="py-3 px-2">
                              <span className="flex items-center gap-1 text-gray-600 dark:text-gray-300">
                                <BookOpen className="w-3 h-3" /> {bundle.course_count}
                              </span>
                            </td>
                            <td className="py-3 px-2 text-gray-600 dark:text-gray-300">
                              {bundle.skill_level || '—'}
                            </td>
                            <td className="py-3 px-2">
                              <Badge className={`text-xs ${bundle.is_active ? STATUS_COLORS.active : STATUS_COLORS.inactive}`}>
                                {bundle.is_active ? (isAr ? 'نشط' : 'Active') : (isAr ? 'معطل' : 'Inactive')}
                              </Badge>
                              {bundle.show_on_landing && (
                                <Badge className="text-xs ms-1 bg-blue-50 text-blue-700 border-blue-200">
                                  {isAr ? 'صفحة هبوط' : 'Landing'}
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
                                title={bundle.is_active ? 'Deactivate' : 'Activate'}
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
              {isAr ? 'تعديل التسعير' : 'Edit Pricing'}
            </DialogTitle>
            <DialogDescription>
              {editingBundle && (isAr ? editingBundle.name_ar || editingBundle.name : editingBundle.name)}
            </DialogDescription>
          </DialogHeader>
          <div className="space-y-4 py-2">
            <div className="space-y-2">
              <Label>{isAr ? 'نوع التسعير' : 'Pricing Type'}</Label>
              <Select
                value={pricingForm.pricing_type}
                onValueChange={(v) => setPricingForm(f => ({ ...f, pricing_type: v as 'free' | 'paid' }))}
              >
                <SelectTrigger>
                  <SelectValue />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="free">{isAr ? 'مجاني' : 'Free'}</SelectItem>
                  <SelectItem value="paid">{isAr ? 'مدفوع' : 'Paid'}</SelectItem>
                </SelectContent>
              </Select>
            </div>
            {pricingForm.pricing_type === 'paid' && (
              <>
                <div className="space-y-2">
                  <Label>{isAr ? 'السعر' : 'Price'}</Label>
                  <Input
                    type="number"
                    min="0"
                    step="0.01"
                    value={pricingForm.price}
                    onChange={(e) => setPricingForm(f => ({ ...f, price: e.target.value }))}
                    placeholder="0.00"
                  />
                </div>
                <div className="space-y-2">
                  <Label>{isAr ? 'العملة' : 'Currency'}</Label>
                  <Select
                    value={pricingForm.currency}
                    onValueChange={(v) => setPricingForm(f => ({ ...f, currency: v as 'EGP' | 'USD' }))}
                  >
                    <SelectTrigger>
                      <SelectValue />
                    </SelectTrigger>
                    <SelectContent>
                      <SelectItem value="EGP">{isAr ? 'جنيه مصري (EGP)' : 'Egyptian Pound (EGP)'}</SelectItem>
                      <SelectItem value="USD">{isAr ? 'دولار أمريكي (USD)' : 'US Dollar (USD)'}</SelectItem>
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
              {isAr ? 'إلغاء' : 'Cancel'}
            </button>
            <button
              onClick={handlePricingSubmit}
              disabled={updatePricingMutation.isPending}
              className="px-4 py-2 text-sm bg-green-600 text-white rounded-md hover:bg-green-700 disabled:opacity-50 flex items-center gap-2 transition-colors"
            >
              {updatePricingMutation.isPending && <Loader2 className="w-4 h-4 animate-spin" />}
              {isAr ? 'حفظ' : 'Save'}
            </button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </div>
  );
}
