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
import { DirIcon } from '@/components/ui/DirIcon';
import { Bdi } from '@/components/ui/Bdi';
import { fmtNumber } from '@/lib/formatAdmin';
import {
  Shield,
  Languages,
  Network,
  ArrowLeft,
  Loader2,
  ShieldOff,
  Search,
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
  value: string;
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
              <p className="text-2xl font-bold text-gray-900 dark:text-white mt-1"><Bdi>{value}</Bdi></p>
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

function Field({ label, children }: { label: string; children: React.ReactNode }) {
  return (
    <div>
      {label} <span className="font-bold text-gray-900 dark:text-white"><Bdi>{children}</Bdi></span>
    </div>
  );
}

export default function AdminContentStandards() {
  const navigate = useNavigate();
  const { t, i18n } = useTranslation();
  const { user, isLoading: authLoading } = useAuth();
  const queryClient = useQueryClient();
  const lang = i18n.language;
  const isAdmin = user?.is_staff === true;

  // Static t() calls on purpose, so the key test and the gate can see every key.
  // A value the server adds later shows as it is.
  const tierLabel = (value: string) => {
    if (value === 'primary') return t('adminContentStandards.tiers.primary');
    if (value === 'secondary') return t('adminContentStandards.tiers.secondary');
    if (value === 'tertiary') return t('adminContentStandards.tiers.tertiary');
    if (value === 'supplementary') return t('adminContentStandards.tiers.supplementary');
    return value;
  };
  const relationLabel = (value: string) => {
    if (value === 'prerequisite') return t('adminContentStandards.relations.prerequisite');
    if (value === 'related') return t('adminContentStandards.relations.related');
    if (value === 'part_of') return t('adminContentStandards.relations.part_of');
    return value;
  };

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
      toast.success(t('adminContentStandards.toast.termDeleted'));
    },
    onError: () => { toast.error(t('adminContentStandards.toast.deleteFailed')); },
  });

  // Delete concept
  const deleteConceptMutation = useMutation({
    mutationFn: async (id: number) => { await client.delete(`/knowledge/concepts/${id}/`); },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['admin-concepts'] });
      queryClient.invalidateQueries({ queryKey: ['admin-concept-relations'] });
      toast.success(t('adminContentStandards.toast.conceptDeleted'));
    },
    onError: () => { toast.error(t('adminContentStandards.toast.deleteFailed')); },
  });

  if (authLoading) return <LoadingSkeleton />;
  if (!isAdmin) {
    return (
      <div className="container mx-auto px-4 py-16 text-center">
        <ShieldOff className="w-16 h-16 text-red-400 mx-auto mb-4" />
        <h1 className="text-2xl font-bold text-gray-900 dark:text-white mb-2">
          {t('adminContentStandards.unauthorized')}
        </h1>
        <p className="text-gray-500">{t('adminContentStandards.unauthorizedBody')}</p>
      </div>
    );
  }

  const th = 'text-start py-3 px-2 font-medium text-gray-500 dark:text-gray-400';

  return (
    <>
      <SEO title={t('adminContentStandards.title')} />
      <div className="container mx-auto px-4 py-8">
        <div className="flex items-center gap-4 mb-6">
          <button
            onClick={() => navigate('/admin')}
            aria-label={t('adminContentStandards.back')}
            className="p-2 rounded-lg hover:bg-gray-100 dark:hover:bg-gray-800 transition-colors"
          >
            <DirIcon><ArrowLeft className="w-5 h-5" /></DirIcon>
          </button>
          <div>
            <h1 className="text-2xl font-bold text-gray-900 dark:text-white">
              {t('adminContentStandards.title')}
            </h1>
            <p className="text-sm text-gray-500 dark:text-gray-400 mt-1">
              {t('adminContentStandards.subtitle')}
            </p>
          </div>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-3 gap-4 mb-8">
          <StatCard
            title={t('adminContentStandards.stats.standards')}
            value={fmtNumber(standards.length, lang)}
            icon={Shield}
            color="bg-blue-50 text-blue-600 dark:bg-blue-900/30 dark:text-blue-400"
          />
          <StatCard
            title={t('adminContentStandards.stats.terms')}
            value={fmtNumber(glossary.length, lang)}
            icon={Languages}
            color="bg-green-50 text-green-600 dark:bg-green-900/30 dark:text-green-400"
          />
          <StatCard
            title={t('adminContentStandards.stats.concepts')}
            value={fmtNumber(concepts.length, lang)}
            icon={Network}
            color="bg-purple-50 text-purple-600 dark:bg-purple-900/30 dark:text-purple-400"
          />
        </div>

        <Tabs defaultValue="standards" className="space-y-6">
          <TabsList>
            <TabsTrigger value="standards">
              <Shield className="w-4 h-4 me-2" />
              {t('adminContentStandards.tabs.standards')}
            </TabsTrigger>
            <TabsTrigger value="glossary">
              <Languages className="w-4 h-4 me-2" />
              {t('adminContentStandards.tabs.glossary')}
            </TabsTrigger>
            <TabsTrigger value="concepts">
              <Network className="w-4 h-4 me-2" />
              {t('adminContentStandards.tabs.concepts')}
            </TabsTrigger>
          </TabsList>

          {/* === Quality Standards Tab === */}
          <TabsContent value="standards">
            <Card>
              <CardHeader>
                <CardTitle className="text-lg">{t('adminContentStandards.standards.title')}</CardTitle>
              </CardHeader>
              <CardContent>
                {stdLoading ? (
                  <div className="flex justify-center py-12"><Loader2 className="w-8 h-8 animate-spin text-gray-400" /></div>
                ) : standards.length === 0 ? (
                  <EmptyState message={t('adminContentStandards.standards.empty')} icon={Shield} />
                ) : (
                  <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                    {standards.map(std => (
                      <motion.div key={std.id} initial={{ opacity: 0, y: 10 }} animate={{ opacity: 1, y: 0 }}>
                        <Card className="border">
                          <CardContent className="pt-4 pb-4 space-y-3">
                            <div className="flex items-center justify-between">
                              <h3 className="font-semibold text-gray-900 dark:text-white"><Bdi>{std.domain_name}</Bdi></h3>
                              {std.require_peer_review && (
                                <Badge variant="outline" className="bg-amber-50 text-amber-700 border-amber-200 text-[10px]">
                                  {t('adminContentStandards.standards.peerReview')}
                                </Badge>
                              )}
                            </div>
                            <div className="grid grid-cols-2 gap-2 text-xs text-gray-500">
                              <Field label={t('adminContentStandards.standards.sources')}>{fmtNumber(std.min_sources_per_course, lang)}</Field>
                              <Field label={t('adminContentStandards.standards.cards')}>{fmtNumber(std.min_cards_per_course, lang)}</Field>
                              <Field label={t('adminContentStandards.standards.minQuality')}>{`${fmtNumber(std.min_quality_score, lang)}%`}</Field>
                              <Field label={t('adminContentStandards.standards.outcomes')}>{fmtNumber(std.min_learning_outcomes, lang)}</Field>
                              <Field label={t('adminContentStandards.standards.aiTemp')}>{fmtNumber(std.max_ai_temperature, lang)}</Field>
                              {std.required_minimum_tier && (
                                <Field label={t('adminContentStandards.standards.minTier')}>{tierLabel(std.required_minimum_tier)}</Field>
                              )}
                            </div>
                            {std.notes && (
                              <p className="text-xs text-gray-400 italic line-clamp-2" dir="auto">{std.notes}</p>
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
                  <CardTitle className="text-lg">{t('adminContentStandards.glossary.title')}</CardTitle>
                  <div className="relative">
                    <Search className="absolute start-3 top-1/2 -translate-y-1/2 w-4 h-4 text-gray-400" />
                    <input
                      type="text"
                      dir="auto"
                      placeholder={t('adminContentStandards.glossary.search')}
                      aria-label={t('adminContentStandards.glossary.search')}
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
                  <EmptyState message={t('adminContentStandards.glossary.empty')} icon={Languages} />
                ) : (
                  <div className="overflow-x-auto">
                    <table className="w-full text-sm">
                      <thead>
                        <tr className="border-b dark:border-gray-700">
                          <th className={th}>{t('adminContentStandards.cols.english')}</th>
                          <th className={th}>{t('adminContentStandards.cols.arabic')}</th>
                          <th className={th}>{t('adminContentStandards.cols.context')}</th>
                          <th className={th}>{t('adminContentStandards.cols.tier')}</th>
                          <th className={th}>{t('adminContentStandards.cols.confidence')}</th>
                          <th className={th}>{t('adminContentStandards.cols.actions')}</th>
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
                              <Bdi dir="ltr">{term.term_en}</Bdi>
                              {term.abbreviation_en && (
                                <span className="text-[10px] text-gray-400 ms-1"><Bdi dir="ltr">({term.abbreviation_en})</Bdi></span>
                              )}
                            </td>
                            <td className="py-3 px-2 text-gray-700 dark:text-gray-300"><Bdi dir="rtl">{term.term_ar}</Bdi></td>
                            <td className="py-3 px-2 text-xs text-gray-500"><Bdi>{term.context || '—'}</Bdi></td>
                            <td className="py-3 px-2">
                              {term.authority_tier && (
                                <Badge variant="outline" className={TIER_COLORS[term.authority_tier] || 'bg-gray-100 text-gray-700'}>
                                  <Bdi>{tierLabel(term.authority_tier)}</Bdi>
                                </Badge>
                              )}
                            </td>
                            <td className="py-3 px-2 text-xs text-gray-500">
                              <Bdi dir="ltr">{term.confidence != null ? `${fmtNumber(Math.round(term.confidence * 100), lang)}%` : '—'}</Bdi>
                            </td>
                            <td className="py-3 px-2">
                              <button
                                onClick={() => {
                                  if (confirm(t('adminContentStandards.glossary.confirmDelete'))) {
                                    deleteTermMutation.mutate(term.id);
                                  }
                                }}
                                disabled={deleteTermMutation.isPending}
                                aria-label={t('adminContentStandards.glossary.deleteNamed', { name: term.term_en })}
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
                    <CardTitle className="text-lg">{t('adminContentStandards.concepts.title')}</CardTitle>
                    <div className="relative">
                      <Search className="absolute start-3 top-1/2 -translate-y-1/2 w-4 h-4 text-gray-400" />
                      <input
                        type="text"
                        dir="auto"
                        placeholder={t('adminContentStandards.concepts.search')}
                        aria-label={t('adminContentStandards.concepts.search')}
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
                    <EmptyState message={t('adminContentStandards.concepts.empty')} icon={Network} />
                  ) : (
                    <div className="overflow-x-auto">
                      <table className="w-full text-sm">
                        <thead>
                          <tr className="border-b dark:border-gray-700">
                            <th className={th}>{t('adminContentStandards.cols.nameEn')}</th>
                            <th className={th}>{t('adminContentStandards.cols.nameAr')}</th>
                            <th className={th}>{t('adminContentStandards.cols.domain')}</th>
                            <th className={th}>{t('adminContentStandards.cols.description')}</th>
                            <th className={th}>{t('adminContentStandards.cols.actions')}</th>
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
                              <td className="py-3 px-2 font-medium text-gray-900 dark:text-white"><Bdi dir="ltr">{concept.name_en}</Bdi></td>
                              <td className="py-3 px-2 text-gray-700 dark:text-gray-300"><Bdi dir="rtl">{concept.name_ar || '—'}</Bdi></td>
                              <td className="py-3 px-2 text-xs text-gray-500"><Bdi>{concept.domain_name || '—'}</Bdi></td>
                              <td className="py-3 px-2 text-xs text-gray-500 max-w-[200px] truncate"><Bdi>{concept.description || '—'}</Bdi></td>
                              <td className="py-3 px-2">
                                <button
                                  onClick={() => {
                                    if (confirm(t('adminContentStandards.concepts.confirmDelete'))) {
                                      deleteConceptMutation.mutate(concept.id);
                                    }
                                  }}
                                  disabled={deleteConceptMutation.isPending}
                                  aria-label={t('adminContentStandards.concepts.deleteNamed', { name: concept.name_en })}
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
                    <CardTitle className="text-lg">{t('adminContentStandards.relations.title')}</CardTitle>
                  </CardHeader>
                  <CardContent>
                    <div className="overflow-x-auto">
                      <table className="w-full text-sm">
                        <thead>
                          <tr className="border-b dark:border-gray-700">
                            <th className={th}>{t('adminContentStandards.cols.source')}</th>
                            <th className={th}>{t('adminContentStandards.cols.relation')}</th>
                            <th className={th}>{t('adminContentStandards.cols.target')}</th>
                            <th className={th}>{t('adminContentStandards.cols.strength')}</th>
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
                              <td className="py-3 px-2 font-medium text-gray-900 dark:text-white"><Bdi>{rel.source_name}</Bdi></td>
                              <td className="py-3 px-2">
                                <Badge variant="outline" className={REL_COLORS[rel.relationship_type] || 'bg-gray-100 text-gray-700'}>
                                  <Bdi>{relationLabel(rel.relationship_type)}</Bdi>
                                </Badge>
                              </td>
                              <td className="py-3 px-2 font-medium text-gray-900 dark:text-white"><Bdi>{rel.target_name}</Bdi></td>
                              <td className="py-3 px-2">
                                <div className="flex items-center gap-2">
                                  <div className="w-12 h-1.5 bg-gray-200 dark:bg-gray-700 rounded-full overflow-hidden">
                                    <div className="h-full bg-teal-600 rounded-full" style={{ width: `${rel.strength * 100}%` }} />
                                  </div>
                                  <span className="text-xs text-gray-500"><Bdi dir="ltr">{fmtNumber(rel.strength, lang)}</Bdi></span>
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
