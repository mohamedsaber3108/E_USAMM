import { useState } from 'react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { useNavigate } from 'react-router-dom';
import { useAuth } from '@/contexts/AuthContext';
import SEO from '@/components/SEO';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs';
import { Badge } from '@/components/ui/badge';
import client from '@/api/client';
import { useTranslation } from 'react-i18next';
import { Bdi } from '@/components/ui/Bdi';
import { DirIcon } from '@/components/ui/DirIcon';
import { fmtNumber } from '@/lib/formatAdmin';
import KnowledgeManagerPanels from '@/components/admin/KnowledgeManagerPanels';
import KnowledgeActivationPanel from '@/components/admin/KnowledgeActivationPanel';
import KnowledgeAssetsPanel from '@/components/admin/KnowledgeAssetsPanel';
import KnowledgeIngestionPanel from '@/components/admin/KnowledgeIngestionPanel';
import {
  BookOpen,
  Library,
  FileCheck,
  Clock,
  CheckCircle,
  XCircle,
  ArrowLeft,
  Search,
  Plus,
  Star,
  ExternalLink,
  Filter,
} from 'lucide-react';

interface KnowledgeSource {
  id: number;
  title: string;
  title_ar: string;
  source_type: string;
  source_type_display: string;
  credibility: number;
  authors: string;
  url: string;
  license?: string;
  collection: number | null;
  tags: { id: number; name: string; slug: string }[];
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

interface GenerationAudit {
  id: number;
  content_type: number;
  object_id: number;
  model_id: string;
  temperature: number;
  max_tokens: number;
  input_tokens: number;
  output_tokens: number;
  generation_time_ms: number;
  quality_score: number | null;
  status: string;
  reviewed_by: number | null;
  reviewed_at: string | null;
  review_notes: string;
  metadata: Record<string, unknown>;
  created_at: string;
}

export default function AdminKnowledge() {
  const { t, i18n } = useTranslation();
  const lang = i18n.language;
  const { user } = useAuth();
  const navigate = useNavigate();
  const queryClient = useQueryClient();
  const [searchTerm, setSearchTerm] = useState('');
  const [typeFilter, setTypeFilter] = useState('');

  const { data: sources = [], isLoading: sourcesLoading } = useQuery({
    queryKey: ['knowledge-sources', searchTerm, typeFilter],
    queryFn: async () => {
      const params: Record<string, string> = {};
      if (searchTerm) params.search = searchTerm;
      if (typeFilter) params.source_type = typeFilter;
      const res = await client.get('/knowledge/sources/', { params });
      return res.data.results || res.data;
    },
  });

  const { data: collections = [] } = useQuery({
    queryKey: ['knowledge-collections'],
    queryFn: async () => {
      const res = await client.get('/knowledge/collections/');
      return res.data.results || res.data;
    },
  });

  const { data: pendingAudits = [] } = useQuery({
    queryKey: ['pending-audits'],
    queryFn: async () => {
      const res = await client.get('/knowledge/audits/pending-review/');
      return res.data.results || res.data;
    },
  });

  const { data: allAudits = [] } = useQuery({
    queryKey: ['all-audits'],
    queryFn: async () => {
      const res = await client.get('/knowledge/audits/');
      return res.data.results || res.data;
    },
  });

  const reviewMutation = useMutation({
    mutationFn: ({ id, status, notes }: { id: number; status: string; notes: string }) =>
      client.post(`/knowledge/audits/${id}/review/`, { status, notes }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['pending-audits'] });
      queryClient.invalidateQueries({ queryKey: ['all-audits'] });
    },
  });

  if (!user?.is_staff) {
    return (
      <div className="min-h-screen flex items-center justify-center">
        <p className="text-gray-500">{t('adminKnowledgePage.adminOnly')}</p>
      </div>
    );
  }

  const credibilityStars = (level: number) =>
    Array.from({ length: 5 }, (_, i) => (
      <Star
        key={i}
        className={`w-3 h-3 ${i < level ? 'text-amber-400 fill-amber-400' : 'text-gray-300'}`}
      />
    ));

  const sourceTypeLabel = (value: string, fallback: string) => {
    if (value === 'book') return t('adminKnowledgePage.types.book');
    if (value === 'paper') return t('adminKnowledgePage.types.paper');
    if (value === 'article') return t('adminKnowledgePage.types.article');
    if (value === 'url') return t('adminKnowledgePage.types.url');
    if (value === 'video') return t('adminKnowledgePage.types.video');
    if (value === 'standard') return t('adminKnowledgePage.types.standard');
    if (value === 'documentation') return t('adminKnowledgePage.types.documentation');
    return fallback || value;
  };

  const auditStatusLabel = (value: string) => {
    if (value === 'approved') return t('adminKnowledgePage.auditStatus.approved');
    if (value === 'auto_approved') return t('adminKnowledgePage.auditStatus.auto_approved');
    if (value === 'rejected') return t('adminKnowledgePage.auditStatus.rejected');
    if (value === 'pending') return t('adminKnowledgePage.auditStatus.pending');
    return value.replace('_', ' ');
  };

  const statusColor = (status: string) => {
    switch (status) {
      case 'approved':
      case 'auto_approved':
        return 'bg-green-100 text-green-700';
      case 'rejected':
        return 'bg-red-100 text-red-700';
      case 'pending':
        return 'bg-amber-100 text-amber-700';
      default:
        return 'bg-gray-100 text-gray-700';
    }
  };

  return (
    <>
      <SEO title={t('adminKnowledgePage.title')} description={t('adminKnowledgePage.seoDescription')} />

      <div className="min-h-screen bg-gray-50 dark:bg-gray-900">
        <div className="container mx-auto px-4 py-8 max-w-7xl">
          {/* Header */}
          <div className="flex items-center gap-4 mb-8">
            <button
              onClick={() => navigate('/admin')}
              className="flex items-center gap-2 text-teal-600 hover:text-teal-700"
            >
              <DirIcon><ArrowLeft className="w-4 h-4" /></DirIcon>
              {t('adminKnowledgePage.back')}
            </button>
            <div>
              <h1 className="text-2xl font-bold text-gray-900 dark:text-white flex items-center gap-2">
                <Library className="w-6 h-6 text-teal-600" />
                {t('adminKnowledgePage.title')}
              </h1>
              <p className="text-gray-500 text-sm">
                {t('adminKnowledgePage.subtitle')}
              </p>
            </div>
          </div>

          {/* Stats Cards */}
          <div className="grid grid-cols-1 sm:grid-cols-4 gap-4 mb-8">
            <Card>
              <CardContent className="p-4 flex items-center gap-3">
                <BookOpen className="w-8 h-8 text-blue-500" />
                <div>
                  <div className="text-2xl font-bold"><Bdi>{fmtNumber((sources as KnowledgeSource[]).length, lang)}</Bdi></div>
                  <div className="text-xs text-gray-500">{t('adminKnowledgePage.stats.sources')}</div>
                </div>
              </CardContent>
            </Card>
            <Card>
              <CardContent className="p-4 flex items-center gap-3">
                <Library className="w-8 h-8 text-purple-500" />
                <div>
                  <div className="text-2xl font-bold"><Bdi>{fmtNumber((collections as SourceCollection[]).length, lang)}</Bdi></div>
                  <div className="text-xs text-gray-500">{t('adminKnowledgePage.stats.collections')}</div>
                </div>
              </CardContent>
            </Card>
            <Card>
              <CardContent className="p-4 flex items-center gap-3">
                <Clock className="w-8 h-8 text-amber-500" />
                <div>
                  <div className="text-2xl font-bold"><Bdi>{fmtNumber((pendingAudits as GenerationAudit[]).length, lang)}</Bdi></div>
                  <div className="text-xs text-gray-500">{t('adminKnowledgePage.stats.pending')}</div>
                </div>
              </CardContent>
            </Card>
            <Card>
              <CardContent className="p-4 flex items-center gap-3">
                <FileCheck className="w-8 h-8 text-green-500" />
                <div>
                  <div className="text-2xl font-bold"><Bdi>{fmtNumber((allAudits as GenerationAudit[]).length, lang)}</Bdi></div>
                  <div className="text-xs text-gray-500">{t('adminKnowledgePage.stats.total')}</div>
                </div>
              </CardContent>
            </Card>
          </div>

          {/* Tabs */}
          <Tabs defaultValue="sources" className="space-y-4">
            <TabsList>
              <TabsTrigger value="sources">{t('adminKnowledgePage.tabs.sources')}</TabsTrigger>
              <TabsTrigger value="collections">{t('adminKnowledgePage.tabs.collections')}</TabsTrigger>
              <TabsTrigger value="review">
                {t('adminKnowledgePage.tabs.review')}
                {(pendingAudits as GenerationAudit[]).length > 0 && (
                  <span className="ms-2 bg-amber-500 text-white text-xs rounded-full px-2 py-0.5">
                    <Bdi>{fmtNumber((pendingAudits as GenerationAudit[]).length, lang)}</Bdi>
                  </span>
                )}
              </TabsTrigger>
              <TabsTrigger value="audits">{t('adminKnowledgePage.tabs.audits')}</TabsTrigger>
              <TabsTrigger value="manager">{t('adminKnowledge.tabManager')}</TabsTrigger>
            </TabsList>

            <TabsContent value="manager">
              <div className="space-y-4">
                <KnowledgeIngestionPanel />
                <KnowledgeAssetsPanel />
                <KnowledgeManagerPanels />
                <KnowledgeActivationPanel />
              </div>
            </TabsContent>

            {/* Sources Tab */}
            <TabsContent value="sources">
              <Card>
                <CardHeader>
                  <div className="flex items-center justify-between">
                    <CardTitle className="text-lg">{t('adminKnowledgePage.sources.title')}</CardTitle>
                    <a
                      href="/admin/knowledge/knowledgesource/add/"
                      target="_blank"
                      className="flex items-center gap-1 px-3 py-1.5 bg-teal-600 text-white rounded-lg text-sm hover:bg-teal-700"
                    >
                      <Plus className="w-4 h-4" /> {t('adminKnowledgePage.sources.add')}
                    </a>
                  </div>
                  <div className="flex gap-2 mt-3">
                    <div className="relative flex-1">
                      <Search className="w-4 h-4 absolute start-3 top-2.5 text-gray-400" />
                      <input
                        type="text"
                        placeholder={t('adminKnowledgePage.sources.search')}
                        aria-label={t('adminKnowledgePage.sources.search')}
                        value={searchTerm}
                        onChange={(e) => setSearchTerm(e.target.value)}
                        className="w-full ps-9 pe-4 py-2 border rounded-lg text-sm dark:bg-gray-800 dark:border-gray-700"
                      />
                    </div>
                    <select
                      value={typeFilter}
                      onChange={(e) => setTypeFilter(e.target.value)}
                      aria-label={t('adminKnowledgePage.sources.typeFilter')}
                      className="px-3 py-2 border rounded-lg text-sm dark:bg-gray-800 dark:border-gray-700"
                    >
                      <option value="">{t('adminKnowledgePage.types.all')}</option>
                      <option value="book">{t('adminKnowledgePage.types.book')}</option>
                      <option value="paper">{t('adminKnowledgePage.types.paper')}</option>
                      <option value="article">{t('adminKnowledgePage.types.article')}</option>
                      <option value="url">{t('adminKnowledgePage.types.url')}</option>
                      <option value="video">{t('adminKnowledgePage.types.video')}</option>
                      <option value="standard">{t('adminKnowledgePage.types.standard')}</option>
                      <option value="documentation">{t('adminKnowledgePage.types.documentation')}</option>
                    </select>
                  </div>
                </CardHeader>
                <CardContent>
                  {sourcesLoading ? (
                    <p className="text-gray-500 text-center py-8">{t('adminKnowledgePage.loading')}</p>
                  ) : (sources as KnowledgeSource[]).length === 0 ? (
                    <div className="text-center py-12 text-gray-500">
                      <BookOpen className="w-12 h-12 mx-auto mb-3 opacity-30" />
                      <p>{t('adminKnowledgePage.sources.empty')}</p>
                    </div>
                  ) : (
                    <div className="space-y-3">
                      {(sources as KnowledgeSource[]).map((source) => (
                        <div
                          key={source.id}
                          className="flex items-center justify-between p-3 bg-gray-50 dark:bg-gray-800 rounded-lg"
                        >
                          <div className="flex-1">
                            <div className="flex items-center gap-2">
                              <span className="font-medium text-sm"><Bdi>{lang.startsWith('ar') && source.title_ar ? source.title_ar : source.title}</Bdi></span>
                              <Badge variant="outline" className="text-xs">
                                {sourceTypeLabel(source.source_type, source.source_type_display)}
                              </Badge>
                              {source.license && (
                                <Badge variant="secondary" className="text-xs">
                                  <Bdi>{source.license}</Bdi>
                                </Badge>
                              )}
                            </div>
                            <div className="flex items-center gap-3 mt-1">
                              {source.authors && (
                                <span className="text-xs text-gray-500"><Bdi>{source.authors}</Bdi></span>
                              )}
                              <div className="flex">{credibilityStars(source.credibility)}</div>
                            </div>
                          </div>
                          <div className="flex items-center gap-2">
                            {source.url && (
                              <a
                                href={source.url}
                                target="_blank"
                                rel="noreferrer"
                                aria-label={t('adminKnowledgePage.sources.open')}
                                className="text-blue-500 hover:text-blue-700"
                              >
                                <ExternalLink className="w-4 h-4" />
                              </a>
                            )}
                          </div>
                        </div>
                      ))}
                    </div>
                  )}
                </CardContent>
              </Card>
            </TabsContent>

            {/* Collections Tab */}
            <TabsContent value="collections">
              <Card>
                <CardHeader>
                  <div className="flex items-center justify-between">
                    <CardTitle className="text-lg">{t('adminKnowledgePage.collections.title')}</CardTitle>
                    <a
                      href="/admin/knowledge/sourcecollection/add/"
                      target="_blank"
                      className="flex items-center gap-1 px-3 py-1.5 bg-teal-600 text-white rounded-lg text-sm hover:bg-teal-700"
                    >
                      <Plus className="w-4 h-4" /> {t('adminKnowledgePage.collections.add')}
                    </a>
                  </div>
                </CardHeader>
                <CardContent>
                  {(collections as SourceCollection[]).length === 0 ? (
                    <div className="text-center py-12 text-gray-500">
                      <Library className="w-12 h-12 mx-auto mb-3 opacity-30" />
                      <p>{t('adminKnowledgePage.collections.empty')}</p>
                    </div>
                  ) : (
                    <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
                      {(collections as SourceCollection[]).map((col) => (
                        <div
                          key={col.id}
                          className="p-4 border rounded-lg dark:border-gray-700 hover:shadow-md transition-shadow"
                        >
                          <h3 className="font-medium"><Bdi>{lang.startsWith('ar') && col.title_ar ? col.title_ar : col.title}</Bdi></h3>
                          {col.description && (
                            <p className="text-xs text-gray-500 mt-1 line-clamp-2">
                              {col.description}
                            </p>
                          )}
                          <div className="flex items-center gap-2 mt-3">
                            <Badge variant="secondary">{t('adminKnowledgePage.collections.sourceCount', { n: fmtNumber(col.source_count, lang) })}</Badge>
                          </div>
                        </div>
                      ))}
                    </div>
                  )}
                </CardContent>
              </Card>
            </TabsContent>

            {/* Review Queue Tab */}
            <TabsContent value="review">
              <Card>
                <CardHeader>
                  <CardTitle className="text-lg flex items-center gap-2">
                    <Clock className="w-5 h-5 text-amber-500" />
                    {t('adminKnowledgePage.review.title', { n: fmtNumber((pendingAudits as GenerationAudit[]).length, lang) })}
                  </CardTitle>
                </CardHeader>
                <CardContent>
                  {(pendingAudits as GenerationAudit[]).length === 0 ? (
                    <div className="text-center py-12 text-gray-500">
                      <CheckCircle className="w-12 h-12 mx-auto mb-3 opacity-30 text-green-500" />
                      <p>{t('adminKnowledgePage.review.empty')}</p>
                    </div>
                  ) : (
                    <div className="space-y-4">
                      {(pendingAudits as GenerationAudit[]).map((audit) => (
                        <div
                          key={audit.id}
                          className="p-4 border rounded-lg dark:border-gray-700"
                        >
                          <div className="flex items-center justify-between mb-2">
                            <div className="flex items-center gap-2">
                              <span className="font-medium text-sm">
                                {t('adminKnowledgePage.review.generation', { id: fmtNumber(audit.id, lang) })}
                              </span>
                              <Badge variant="outline" className="text-xs">
                                <Bdi dir="ltr">{audit.model_id}</Bdi>
                              </Badge>
                            </div>
                            <span className="text-xs text-gray-500">
                              <Bdi>{new Date(audit.created_at).toLocaleDateString()}</Bdi>
                            </span>
                          </div>
                          <div className="grid grid-cols-4 gap-2 text-xs text-gray-600 mb-3">
                            <div>{t('adminKnowledgePage.review.temp')}: <Bdi>{fmtNumber(audit.temperature, lang)}</Bdi></div>
                            <div>{t('adminKnowledgePage.review.tokens')}: <Bdi>{fmtNumber(audit.max_tokens, lang)}</Bdi></div>
                            <div>{t('adminKnowledgePage.review.time')}: <Bdi dir="ltr">{fmtNumber(audit.generation_time_ms, lang)} {t('adminKnowledgePage.ms')}</Bdi></div>
                            <div>
                              {t('adminKnowledgePage.review.score')}: <Bdi>{audit.quality_score === null ? t('adminKnowledgePage.review.noScore') : fmtNumber(audit.quality_score, lang)}</Bdi>
                            </div>
                          </div>
                          {audit.metadata && (audit.metadata as Record<string, unknown>).title && (
                            <p className="text-sm text-gray-700 dark:text-gray-300 mb-3">
                              {t('adminKnowledgePage.review.content')}: <Bdi>{(audit.metadata as Record<string, unknown>).title as string}</Bdi>
                            </p>
                          )}
                          <div className="flex gap-2">
                            <button
                              onClick={() =>
                                reviewMutation.mutate({
                                  id: audit.id,
                                  status: 'approved',
                                  notes: '',
                                })
                              }
                              className="flex items-center gap-1 px-3 py-1.5 bg-green-600 text-white rounded text-sm hover:bg-green-700"
                            >
                              <CheckCircle className="w-3 h-3" /> {t('adminKnowledgePage.review.approve')}
                            </button>
                            <button
                              onClick={() => {
                                const notes = prompt(t('adminKnowledgePage.review.rejectPrompt'));
                                if (notes !== null) {
                                  reviewMutation.mutate({
                                    id: audit.id,
                                    status: 'rejected',
                                    notes,
                                  });
                                }
                              }}
                              className="flex items-center gap-1 px-3 py-1.5 bg-red-600 text-white rounded text-sm hover:bg-red-700"
                            >
                              <XCircle className="w-3 h-3" /> {t('adminKnowledgePage.review.reject')}
                            </button>
                          </div>
                        </div>
                      ))}
                    </div>
                  )}
                </CardContent>
              </Card>
            </TabsContent>

            {/* All Audits Tab */}
            <TabsContent value="audits">
              <Card>
                <CardHeader>
                  <CardTitle className="text-lg">{t('adminKnowledgePage.audits.title')}</CardTitle>
                </CardHeader>
                <CardContent>
                  {(allAudits as GenerationAudit[]).length === 0 ? (
                    <p className="text-center py-8 text-gray-500">{t('adminKnowledgePage.audits.empty')}</p>
                  ) : (
                    <div className="overflow-x-auto">
                      <table className="w-full text-sm">
                        <thead>
                          <tr className="border-b dark:border-gray-700">
                            <th className="text-start py-2 px-2">#</th>
                            <th className="text-start py-2 px-2">{t('adminKnowledgePage.audits.model')}</th>
                            <th className="text-start py-2 px-2">{t('adminKnowledgePage.audits.status')}</th>
                            <th className="text-start py-2 px-2">{t('adminKnowledgePage.review.score')}</th>
                            <th className="text-start py-2 px-2">{t('adminKnowledgePage.review.time')}</th>
                            <th className="text-start py-2 px-2">{t('adminKnowledgePage.audits.date')}</th>
                          </tr>
                        </thead>
                        <tbody>
                          {(allAudits as GenerationAudit[]).map((audit) => (
                            <tr
                              key={audit.id}
                              className="border-b dark:border-gray-800 hover:bg-gray-50 dark:hover:bg-gray-800"
                            >
                              <td className="py-2 px-2"><Bdi>{fmtNumber(audit.id, lang)}</Bdi></td>
                              <td className="py-2 px-2 font-mono text-xs">
                                <Bdi dir="ltr">{audit.model_id.split('.').pop()}</Bdi>
                              </td>
                              <td className="py-2 px-2">
                                <span
                                  className={`px-2 py-0.5 rounded text-xs ${statusColor(audit.status)}`}
                                >
                                  {auditStatusLabel(audit.status)}
                                </span>
                              </td>
                              <td className="py-2 px-2"><Bdi>{fmtNumber(audit.quality_score, lang)}</Bdi></td>
                              <td className="py-2 px-2"><Bdi dir="ltr">{fmtNumber(audit.generation_time_ms, lang)} {t('adminKnowledgePage.ms')}</Bdi></td>
                              <td className="py-2 px-2 text-gray-500">
                                <Bdi>{new Date(audit.created_at).toLocaleDateString()}</Bdi>
                              </td>
                            </tr>
                          ))}
                        </tbody>
                      </table>
                    </div>
                  )}
                </CardContent>
              </Card>
            </TabsContent>
          </Tabs>
        </div>
      </div>
    </>
  );
}
