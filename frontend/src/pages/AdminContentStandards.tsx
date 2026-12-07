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
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs';
import {
  Shield,
  Languages,
  Network,
  ArrowLeft,
  Loader2,
  ShieldOff,
  Search,
  BookOpen,
  Pencil,
  Trash2,
} from 'lucide-react';

// Types
interface QualityStandard {
  id: number;
  domain: number;
  domain_name: string;
  min_sources_per_course: number;
  min_sources_per_card: number;
  min_quality_score: number;
  min_cards_per_course: number;
  min_learning_outcomes: number;
  require_peer_review: boolean;
  max_ai_temperature: number;
  card_distribution: Record<string, unknown>;
  notes: string;
  required_minimum_tier: string;
  recency_penalty_rate: number | null;
  domain_evidence_profile: Record<string, unknown>;
}

interface GlossaryTerm {
  id: number;
  term_en: string;
  term_ar: string;
  context: string;
  notes: string;
  abbreviation_en: string;
  abbreviation_ar: string;
  definition: string;
  domain: number | null;
  domain_name: string | null;
  authority_tier: string;
  confidence: number | null;
  version: number;
  render_mode: string;
}

interface ConceptItem {
  id: number;
  domain: number | null;
  domain_name: string | null;
  name_en: string;
  name_ar: string;
  description: string;
  terminology: number | null;
  created_at: string;
}

interface ConceptRelation {
  id: number;
  source_concept: number;
  source_name: string;
  target_concept: number;
  target_name: string;
  relationship_type: string;
  strength: number;
}

const TIER_COLORS: Record<string, string> = {
  primary: 'bg-green-100 text-green-700 border-green-200',
  secondary: 'bg-blue-100 text-blue-700 border-blue-200',
  tertiary: 'bg-amber-100 text-amber-700 border-amber-200',
  supplementary: 'bg-gray-100 text-gray-700 border-gray-200',
};

const REL_COLORS: Record<string, string> = {
  prerequisite: 'bg-red-100 text-red-700 border-red-200',
  related: 'bg-blue-100 text-blue-700 border-blue-200',
  part_of: 'bg-purple-100 text-purple-700 border-purple-200',
};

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
    <motion.div initial={{ opacity: 0, y: 20 }} animate={{ opacity: 1, y: 0 }} transition={{ duration: 0.3 }}>
      <Card>
        <CardContent className="pt-6">
          <div className="flex items-start justify-between">
            <div>
              <p className="text-sm font-medium text-gray-500 dark:text-gray-400">{title}</p>
              <p className="text-2xl font-bold text-gray-900 dark:text-white mt-1">{value}</p>
            </div>
            <div className={`p-3 rounded-lg ${color}`}><Icon className="w-5 h-5" /></div>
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
        <div className="grid grid-cols-1 md:grid-cols-3 gap-4 mb-8">
          {[1, 2, 3].map(i => <div key={i} className="h-24 bg-gray-200 dark:bg-gray-700 rounded-lg" />)}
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

export default function AdminContentStandards() {
  const navigate = useNavigate();
  const { i18n } = useTranslation();
  const { user, isLoading: authLoading } = useAuth();
  const queryClient = useQueryClient();
  const isAr = i18n.language === 'ar';
  const isAdmin = user?.is_staff === true;

  const [glossarySearch, setGlossarySearch] = useState('');
  const [conceptSearch, setConceptSearch] = useState('');

  // Quality Standards
  const { data: standards = [], isLoading: stdLoading } = useQuery<QualityStandard[]>({
    queryKey: ['admin-quality-standards'],
    queryFn: async () => { const r = await client.get('/knowledge/standards/'); return listData<QualityStandard>(r.data); },
    enabled: !!isAdmin,
  });

  // Glossary
  const { data: glossary = [], isLoading: glossaryLoading } = useQuery<GlossaryTerm[]>({
    queryKey: ['admin-glossary', glossarySearch],
    queryFn: async () => {
      const params: Record<string, string> = {};
      if (glossarySearch) params.search = glossarySearch;
      const r = await client.get('/translation/glossary/', { params });
      return listData<GlossaryTerm>(r.data);
    },
    enabled: !!isAdmin,
  });

  // Concepts
  const { data: concepts = [], isLoading: conceptsLoading } = useQuery<ConceptItem[]>({
    queryKey: ['admin-concepts', conceptSearch],
    queryFn: async () => {
      const params: Record<string, string> = {};
      if (conceptSearch) params.search = conceptSearch;
      const r = await client.get('/knowledge/concepts/', { params });
      return listData<ConceptItem>(r.data);
    },
    enabled: !!isAdmin,
  });

  // Concept Relationships
  const { data: relations = [] } = useQuery<ConceptRelation[]>({
    queryKey: ['admin-concept-relations'],
    queryFn: async () => { const r = await client.get('/knowledge/concept-relationships/'); return listData<ConceptRelation>(r.data); },
    enabled: !!isAdmin,
  });

  // Delete glossary term
  const deleteTermMutation = useMutation({
    mutationFn: async (id: number) => { await client.delete(`/translation/glossary/${id}/`); },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['admin-glossary'] });
      toast.success(isAr ? 'تم حذف المصطلح' : 'Term deleted');
    },
    onError: () => { toast.error(isAr ? 'فشل الحذف' : 'Delete failed'); },
  });

  // Delete concept
  const deleteConceptMutation = useMutation({
    mutationFn: async (id: number) => { await client.delete(`/knowledge/concepts/${id}/`); },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['admin-concepts'] });
      queryClient.invalidateQueries({ queryKey: ['admin-concept-relations'] });
      toast.success(isAr ? 'تم حذف المفهوم' : 'Concept deleted');
    },
    onError: () => { toast.error(isAr ? 'فشل الحذف' : 'Delete failed'); },
  });

  if (authLoading) return <LoadingSkeleton />;
  if (!isAdmin) {
    return (
      <div className="container mx-auto px-4 py-16 text-center">
        <ShieldOff className="w-16 h-16 text-red-400 mx-auto mb-4" />
        <h1 className="text-2xl font-bold text-gray-900 dark:text-white mb-2">
          {isAr ? 'غير مصرح' : 'Unauthorized'}
        </h1>
        <p className="text-gray-500">{isAr ? 'هذه الصفحة للمشرفين فقط' : 'This page is for administrators only'}</p>
      </div>
    );
  }

  return (
    <>
      <SEO title={isAr ? 'معايير المحتوى' : 'Content Standards'} />
      <div className="container mx-auto px-4 py-8">
        <div className="flex items-center gap-4 mb-6">
          <button
            onClick={() => navigate('/admin')}
            className="p-2 rounded-lg hover:bg-gray-100 dark:hover:bg-gray-800 transition-colors"
          >
            <ArrowLeft className="w-5 h-5" />
          </button>
          <div>
            <h1 className="text-2xl font-bold text-gray-900 dark:text-white">
              {isAr ? 'معايير المحتوى' : 'Content Standards'}
            </h1>
            <p className="text-sm text-gray-500 dark:text-gray-400 mt-1">
              {isAr ? 'معايير الجودة، مسرد المصطلحات، ورسم المفاهيم' : 'Quality standards, terminology glossary, and concept graph'}
            </p>
          </div>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-3 gap-4 mb-8">
          <StatCard
            title={isAr ? 'معايير الجودة' : 'Quality Standards'}
            value={standards.length}
            icon={Shield}
            color="bg-blue-50 text-blue-600 dark:bg-blue-900/30 dark:text-blue-400"
          />
          <StatCard
            title={isAr ? 'مصطلحات' : 'Glossary Terms'}
            value={glossary.length}
            icon={Languages}
            color="bg-green-50 text-green-600 dark:bg-green-900/30 dark:text-green-400"
          />
          <StatCard
            title={isAr ? 'مفاهيم' : 'Concepts'}
            value={concepts.length}
            icon={Network}
            color="bg-purple-50 text-purple-600 dark:bg-purple-900/30 dark:text-purple-400"
          />
        </div>

        <Tabs defaultValue="standards" className="space-y-6">
          <TabsList>
            <TabsTrigger value="standards">
              <Shield className="w-4 h-4 me-2" />
              {isAr ? 'معايير الجودة' : 'Quality Standards'}
            </TabsTrigger>
            <TabsTrigger value="glossary">
              <Languages className="w-4 h-4 me-2" />
              {isAr ? 'المصطلحات' : 'Glossary'}
            </TabsTrigger>
            <TabsTrigger value="concepts">
              <Network className="w-4 h-4 me-2" />
              {isAr ? 'رسم المفاهيم' : 'Concept Graph'}
            </TabsTrigger>
          </TabsList>

          {/* === Quality Standards Tab === */}
          <TabsContent value="standards">
            <Card>
              <CardHeader>
                <CardTitle className="text-lg">{isAr ? 'معايير الجودة حسب المجال' : 'Quality Standards by Domain'}</CardTitle>
              </CardHeader>
              <CardContent>
                {stdLoading ? (
                  <div className="flex justify-center py-12"><Loader2 className="w-8 h-8 animate-spin text-gray-400" /></div>
                ) : standards.length === 0 ? (
                  <EmptyState message={isAr ? 'لا توجد معايير' : 'No quality standards defined'} icon={Shield} />
                ) : (
                  <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                    {standards.map(std => (
                      <motion.div key={std.id} initial={{ opacity: 0, y: 10 }} animate={{ opacity: 1, y: 0 }}>
                        <Card className="border">
                          <CardContent className="pt-4 pb-4 space-y-3">
                            <div className="flex items-center justify-between">
                              <h3 className="font-semibold text-gray-900 dark:text-white">{std.domain_name}</h3>
                              {std.require_peer_review && (
                                <Badge variant="outline" className="bg-amber-50 text-amber-700 border-amber-200 text-[10px]">
                                  {isAr ? 'مراجعة أقران' : 'Peer Review'}
                                </Badge>
                              )}
                            </div>
                            <div className="grid grid-cols-2 gap-2 text-xs text-gray-500">
                              <div>{isAr ? 'مصادر/دورة:' : 'Sources/Course:'} <span className="font-bold text-gray-900 dark:text-white">{std.min_sources_per_course}</span></div>
                              <div>{isAr ? 'بطاقات/دورة:' : 'Cards/Course:'} <span className="font-bold text-gray-900 dark:text-white">{std.min_cards_per_course}</span></div>
                              <div>{isAr ? 'جودة دنيا:' : 'Min Quality:'} <span className="font-bold text-gray-900 dark:text-white">{std.min_quality_score}%</span></div>
                              <div>{isAr ? 'نتائج تعلم:' : 'Outcomes:'} <span className="font-bold text-gray-900 dark:text-white">{std.min_learning_outcomes}</span></div>
                              <div>{isAr ? 'حرارة AI:' : 'AI Temp:'} <span className="font-bold text-gray-900 dark:text-white">{std.max_ai_temperature}</span></div>
                              {std.required_minimum_tier && (
                                <div>{isAr ? 'طبقة دنيا:' : 'Min Tier:'} <span className="font-bold text-gray-900 dark:text-white">{std.required_minimum_tier}</span></div>
                              )}
                            </div>
                            {std.notes && (
                              <p className="text-xs text-gray-400 italic line-clamp-2">{std.notes}</p>
                            )}
                          </CardContent>
                        </Card>
                      </motion.div>
                    ))}
                  </div>
                )}
              </CardContent>
            </Card>
          </TabsContent>

          {/* === Glossary Tab === */}
          <TabsContent value="glossary">
            <Card>
              <CardHeader>
                <div className="flex flex-col sm:flex-row justify-between gap-4">
                  <CardTitle className="text-lg">{isAr ? 'مسرد المصطلحات' : 'Translation Glossary (Terminology Engine)'}</CardTitle>
                  <div className="relative">
                    <Search className="absolute start-3 top-1/2 -translate-y-1/2 w-4 h-4 text-gray-400" />
                    <input
                      type="text"
                      placeholder={isAr ? 'بحث عن مصطلح...' : 'Search terms...'}
                      value={glossarySearch}
                      onChange={e => setGlossarySearch(e.target.value)}
                      className="ps-9 pe-3 py-2 border rounded-lg text-sm bg-white dark:bg-gray-800 dark:border-gray-600 w-56"
                    />
                  </div>
                </div>
              </CardHeader>
              <CardContent>
                {glossaryLoading ? (
                  <div className="flex justify-center py-12"><Loader2 className="w-8 h-8 animate-spin text-gray-400" /></div>
                ) : glossary.length === 0 ? (
                  <EmptyState message={isAr ? 'لا توجد مصطلحات' : 'No glossary terms found'} icon={Languages} />
                ) : (
                  <div className="overflow-x-auto">
                    <table className="w-full text-sm">
                      <thead>
                        <tr className="border-b dark:border-gray-700">
                          <th className="text-start py-3 px-2 font-medium text-gray-500 dark:text-gray-400">{isAr ? 'الإنجليزية' : 'English'}</th>
                          <th className="text-start py-3 px-2 font-medium text-gray-500 dark:text-gray-400">{isAr ? 'العربية' : 'Arabic'}</th>
                          <th className="text-start py-3 px-2 font-medium text-gray-500 dark:text-gray-400">{isAr ? 'السياق' : 'Context'}</th>
                          <th className="text-start py-3 px-2 font-medium text-gray-500 dark:text-gray-400">{isAr ? 'الطبقة' : 'Tier'}</th>
                          <th className="text-start py-3 px-2 font-medium text-gray-500 dark:text-gray-400">{isAr ? 'الثقة' : 'Confidence'}</th>
                          <th className="text-start py-3 px-2 font-medium text-gray-500 dark:text-gray-400">{isAr ? 'الإجراءات' : 'Actions'}</th>
                        </tr>
                      </thead>
                      <tbody>
                        {glossary.map(term => (
                          <motion.tr
                            key={term.id}
                            initial={{ opacity: 0 }}
                            animate={{ opacity: 1 }}
                            className="border-b dark:border-gray-700/50 hover:bg-gray-50 dark:hover:bg-gray-800/50"
                          >
                            <td className="py-3 px-2 font-medium text-gray-900 dark:text-white">
                              {term.term_en}
                              {term.abbreviation_en && (
                                <span className="text-[10px] text-gray-400 ms-1">({term.abbreviation_en})</span>
                              )}
                            </td>
                            <td className="py-3 px-2 text-gray-700 dark:text-gray-300" dir="rtl">{term.term_ar}</td>
                            <td className="py-3 px-2 text-xs text-gray-500">{term.context || '—'}</td>
                            <td className="py-3 px-2">
                              {term.authority_tier && (
                                <Badge variant="outline" className={TIER_COLORS[term.authority_tier] || 'bg-gray-100 text-gray-700'}>
                                  {term.authority_tier}
                                </Badge>
                              )}
                            </td>
                            <td className="py-3 px-2 text-xs text-gray-500">
                              {term.confidence != null ? `${Math.round(term.confidence * 100)}%` : '—'}
                            </td>
                            <td className="py-3 px-2">
                              <button
                                onClick={() => {
                                  if (confirm(isAr ? 'حذف هذا المصطلح؟' : 'Delete this term?')) {
                                    deleteTermMutation.mutate(term.id);
                                  }
                                }}
                                disabled={deleteTermMutation.isPending}
                                className="text-red-600 hover:text-red-700 disabled:opacity-50"
                              >
                                <Trash2 className="w-3.5 h-3.5" />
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
          </TabsContent>

          {/* === Concept Graph Tab === */}
          <TabsContent value="concepts">
            <div className="space-y-4">
              <Card>
                <CardHeader>
                  <div className="flex flex-col sm:flex-row justify-between gap-4">
                    <CardTitle className="text-lg">{isAr ? 'المفاهيم' : 'Concepts'}</CardTitle>
                    <div className="relative">
                      <Search className="absolute start-3 top-1/2 -translate-y-1/2 w-4 h-4 text-gray-400" />
                      <input
                        type="text"
                        placeholder={isAr ? 'بحث...' : 'Search concepts...'}
                        value={conceptSearch}
                        onChange={e => setConceptSearch(e.target.value)}
                        className="ps-9 pe-3 py-2 border rounded-lg text-sm bg-white dark:bg-gray-800 dark:border-gray-600 w-56"
                      />
                    </div>
                  </div>
                </CardHeader>
                <CardContent>
                  {conceptsLoading ? (
                    <div className="flex justify-center py-12"><Loader2 className="w-8 h-8 animate-spin text-gray-400" /></div>
                  ) : concepts.length === 0 ? (
                    <EmptyState message={isAr ? 'لا توجد مفاهيم' : 'No concepts found'} icon={Network} />
                  ) : (
                    <div className="overflow-x-auto">
                      <table className="w-full text-sm">
                        <thead>
                          <tr className="border-b dark:border-gray-700">
                            <th className="text-start py-3 px-2 font-medium text-gray-500 dark:text-gray-400">{isAr ? 'الإنجليزية' : 'Name (EN)'}</th>
                            <th className="text-start py-3 px-2 font-medium text-gray-500 dark:text-gray-400">{isAr ? 'العربية' : 'Name (AR)'}</th>
                            <th className="text-start py-3 px-2 font-medium text-gray-500 dark:text-gray-400">{isAr ? 'المجال' : 'Domain'}</th>
                            <th className="text-start py-3 px-2 font-medium text-gray-500 dark:text-gray-400">{isAr ? 'الوصف' : 'Description'}</th>
                            <th className="text-start py-3 px-2 font-medium text-gray-500 dark:text-gray-400">{isAr ? 'الإجراءات' : 'Actions'}</th>
                          </tr>
                        </thead>
                        <tbody>
                          {concepts.map(concept => (
                            <motion.tr
                              key={concept.id}
                              initial={{ opacity: 0 }}
                              animate={{ opacity: 1 }}
                              className="border-b dark:border-gray-700/50 hover:bg-gray-50 dark:hover:bg-gray-800/50"
                            >
                              <td className="py-3 px-2 font-medium text-gray-900 dark:text-white">{concept.name_en}</td>
                              <td className="py-3 px-2 text-gray-700 dark:text-gray-300" dir="rtl">{concept.name_ar || '—'}</td>
                              <td className="py-3 px-2 text-xs text-gray-500">{concept.domain_name || '—'}</td>
                              <td className="py-3 px-2 text-xs text-gray-500 max-w-[200px] truncate">{concept.description || '—'}</td>
                              <td className="py-3 px-2">
                                <button
                                  onClick={() => {
                                    if (confirm(isAr ? 'حذف هذا المفهوم؟' : 'Delete this concept?')) {
                                      deleteConceptMutation.mutate(concept.id);
                                    }
                                  }}
                                  disabled={deleteConceptMutation.isPending}
                                  className="text-red-600 hover:text-red-700 disabled:opacity-50"
                                >
                                  <Trash2 className="w-3.5 h-3.5" />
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

              {/* Concept Relationships */}
              {relations.length > 0 && (
                <Card>
                  <CardHeader>
                    <CardTitle className="text-lg">{isAr ? 'العلاقات بين المفاهيم' : 'Concept Relationships'}</CardTitle>
                  </CardHeader>
                  <CardContent>
                    <div className="overflow-x-auto">
                      <table className="w-full text-sm">
                        <thead>
                          <tr className="border-b dark:border-gray-700">
                            <th className="text-start py-3 px-2 font-medium text-gray-500 dark:text-gray-400">{isAr ? 'المصدر' : 'Source'}</th>
                            <th className="text-start py-3 px-2 font-medium text-gray-500 dark:text-gray-400">{isAr ? 'العلاقة' : 'Relation'}</th>
                            <th className="text-start py-3 px-2 font-medium text-gray-500 dark:text-gray-400">{isAr ? 'الهدف' : 'Target'}</th>
                            <th className="text-start py-3 px-2 font-medium text-gray-500 dark:text-gray-400">{isAr ? 'القوة' : 'Strength'}</th>
                          </tr>
                        </thead>
                        <tbody>
                          {relations.map(rel => (
                            <motion.tr
                              key={rel.id}
                              initial={{ opacity: 0 }}
                              animate={{ opacity: 1 }}
                              className="border-b dark:border-gray-700/50"
                            >
                              <td className="py-3 px-2 font-medium text-gray-900 dark:text-white">{rel.source_name}</td>
                              <td className="py-3 px-2">
                                <Badge variant="outline" className={REL_COLORS[rel.relationship_type] || 'bg-gray-100 text-gray-700'}>
                                  {rel.relationship_type}
                                </Badge>
                              </td>
                              <td className="py-3 px-2 font-medium text-gray-900 dark:text-white">{rel.target_name}</td>
                              <td className="py-3 px-2">
                                <div className="flex items-center gap-2">
                                  <div className="w-12 h-1.5 bg-gray-200 dark:bg-gray-700 rounded-full overflow-hidden">
                                    <div className="h-full bg-teal-600 rounded-full" style={{ width: `${rel.strength * 100}%` }} />
                                  </div>
                                  <span className="text-xs text-gray-500">{rel.strength}</span>
                                </div>
                              </td>
                            </motion.tr>
                          ))}
                        </tbody>
                      </table>
                    </div>
                  </CardContent>
                </Card>
              )}
            </div>
          </TabsContent>
        </Tabs>
      </div>
    </>
  );
}
