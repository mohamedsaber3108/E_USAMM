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
  const { t } = useTranslation();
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
        <p className="text-gray-500">Admin access required</p>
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
      <SEO title="Knowledge Library" description="Manage knowledge sources and review AI generations" />

      <div className="min-h-screen bg-gray-50 dark:bg-gray-900">
        <div className="container mx-auto px-4 py-8 max-w-7xl">
          {/* Header */}
          <div className="flex items-center gap-4 mb-8">
            <button
              onClick={() => navigate('/admin')}
              className="flex items-center gap-2 text-teal-600 hover:text-teal-700"
            >
              <ArrowLeft className="w-4 h-4" />
              Back
            </button>
            <div>
              <h1 className="text-2xl font-bold text-gray-900 dark:text-white flex items-center gap-2">
                <Library className="w-6 h-6 text-teal-600" />
                Knowledge Library
              </h1>
              <p className="text-gray-500 text-sm">
                Manage sources, citations, and review AI generations
              </p>
            </div>
          </div>

          {/* Stats Cards */}
          <div className="grid grid-cols-1 sm:grid-cols-4 gap-4 mb-8">
            <Card>
              <CardContent className="p-4 flex items-center gap-3">
                <BookOpen className="w-8 h-8 text-blue-500" />
                <div>
                  <div className="text-2xl font-bold">{(sources as KnowledgeSource[]).length}</div>
                  <div className="text-xs text-gray-500">Sources</div>
                </div>
              </CardContent>
            </Card>
            <Card>
              <CardContent className="p-4 flex items-center gap-3">
                <Library className="w-8 h-8 text-purple-500" />
                <div>
                  <div className="text-2xl font-bold">{(collections as SourceCollection[]).length}</div>
                  <div className="text-xs text-gray-500">Collections</div>
                </div>
              </CardContent>
            </Card>
            <Card>
              <CardContent className="p-4 flex items-center gap-3">
                <Clock className="w-8 h-8 text-amber-500" />
                <div>
                  <div className="text-2xl font-bold">{(pendingAudits as GenerationAudit[]).length}</div>
                  <div className="text-xs text-gray-500">Pending Review</div>
                </div>
              </CardContent>
            </Card>
            <Card>
              <CardContent className="p-4 flex items-center gap-3">
                <FileCheck className="w-8 h-8 text-green-500" />
                <div>
                  <div className="text-2xl font-bold">{(allAudits as GenerationAudit[]).length}</div>
                  <div className="text-xs text-gray-500">Total Generations</div>
                </div>
              </CardContent>
            </Card>
          </div>

          {/* Tabs */}
          <Tabs defaultValue="sources" className="space-y-4">
            <TabsList>
              <TabsTrigger value="sources">Sources</TabsTrigger>
              <TabsTrigger value="collections">Collections</TabsTrigger>
              <TabsTrigger value="review">
                Review Queue
                {(pendingAudits as GenerationAudit[]).length > 0 && (
                  <span className="ms-2 bg-amber-500 text-white text-xs rounded-full px-2 py-0.5">
                    {(pendingAudits as GenerationAudit[]).length}
                  </span>
                )}
              </TabsTrigger>
              <TabsTrigger value="audits">All Audits</TabsTrigger>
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
                    <CardTitle className="text-lg">Knowledge Sources</CardTitle>
                    <a
                      href="/admin/knowledge/knowledgesource/add/"
                      target="_blank"
                      className="flex items-center gap-1 px-3 py-1.5 bg-teal-600 text-white rounded-lg text-sm hover:bg-teal-700"
                    >
                      <Plus className="w-4 h-4" /> Add Source
                    </a>
                  </div>
                  <div className="flex gap-2 mt-3">
                    <div className="relative flex-1">
                      <Search className="w-4 h-4 absolute start-3 top-2.5 text-gray-400" />
                      <input
                        type="text"
                        placeholder="Search sources..."
                        value={searchTerm}
                        onChange={(e) => setSearchTerm(e.target.value)}
                        className="w-full ps-9 pe-4 py-2 border rounded-lg text-sm dark:bg-gray-800 dark:border-gray-700"
                      />
                    </div>
                    <select
                      value={typeFilter}
                      onChange={(e) => setTypeFilter(e.target.value)}
                      className="px-3 py-2 border rounded-lg text-sm dark:bg-gray-800 dark:border-gray-700"
                    >
                      <option value="">All Types</option>
                      <option value="book">Book</option>
                      <option value="paper">Paper</option>
                      <option value="article">Article</option>
                      <option value="url">Web Resource</option>
                      <option value="video">Video</option>
                      <option value="standard">Standard</option>
                      <option value="documentation">Documentation</option>
                    </select>
                  </div>
                </CardHeader>
                <CardContent>
                  {sourcesLoading ? (
                    <p className="text-gray-500 text-center py-8">Loading...</p>
                  ) : (sources as KnowledgeSource[]).length === 0 ? (
                    <div className="text-center py-12 text-gray-500">
                      <BookOpen className="w-12 h-12 mx-auto mb-3 opacity-30" />
                      <p>No sources yet. Add your first knowledge source.</p>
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
                              <span className="font-medium text-sm">{source.title}</span>
                              <Badge variant="outline" className="text-xs">
                                {source.source_type_display}
                              </Badge>
                              {source.license && (
                                <Badge variant="secondary" className="text-xs">
                                  {source.license}
                                </Badge>
                              )}
                            </div>
                            <div className="flex items-center gap-3 mt-1">
                              {source.authors && (
                                <span className="text-xs text-gray-500">{source.authors}</span>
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
                    <CardTitle className="text-lg">Source Collections</CardTitle>
                    <a
                      href="/admin/knowledge/sourcecollection/add/"
                      target="_blank"
                      className="flex items-center gap-1 px-3 py-1.5 bg-teal-600 text-white rounded-lg text-sm hover:bg-teal-700"
                    >
                      <Plus className="w-4 h-4" /> Add Collection
                    </a>
                  </div>
                </CardHeader>
                <CardContent>
                  {(collections as SourceCollection[]).length === 0 ? (
                    <div className="text-center py-12 text-gray-500">
                      <Library className="w-12 h-12 mx-auto mb-3 opacity-30" />
                      <p>No collections yet.</p>
                    </div>
                  ) : (
                    <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
                      {(collections as SourceCollection[]).map((col) => (
                        <div
                          key={col.id}
                          className="p-4 border rounded-lg dark:border-gray-700 hover:shadow-md transition-shadow"
                        >
                          <h3 className="font-medium">{col.title}</h3>
                          {col.description && (
                            <p className="text-xs text-gray-500 mt-1 line-clamp-2">
                              {col.description}
                            </p>
                          )}
                          <div className="flex items-center gap-2 mt-3">
                            <Badge variant="secondary">{col.source_count} sources</Badge>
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
                    Pending Review ({(pendingAudits as GenerationAudit[]).length})
                  </CardTitle>
                </CardHeader>
                <CardContent>
                  {(pendingAudits as GenerationAudit[]).length === 0 ? (
                    <div className="text-center py-12 text-gray-500">
                      <CheckCircle className="w-12 h-12 mx-auto mb-3 opacity-30 text-green-500" />
                      <p>All generations reviewed. Nothing pending.</p>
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
                                Generation #{audit.id}
                              </span>
                              <Badge variant="outline" className="text-xs">
                                {audit.model_id}
                              </Badge>
                            </div>
                            <span className="text-xs text-gray-500">
                              {new Date(audit.created_at).toLocaleDateString()}
                            </span>
                          </div>
                          <div className="grid grid-cols-4 gap-2 text-xs text-gray-600 mb-3">
                            <div>Temp: {audit.temperature}</div>
                            <div>Tokens: {audit.max_tokens}</div>
                            <div>Time: {audit.generation_time_ms}ms</div>
                            <div>
                              Score: {audit.quality_score ?? 'N/A'}
                            </div>
                          </div>
                          {audit.metadata && (audit.metadata as Record<string, unknown>).title && (
                            <p className="text-sm text-gray-700 dark:text-gray-300 mb-3">
                              Content: {(audit.metadata as Record<string, unknown>).title as string}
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
                              <CheckCircle className="w-3 h-3" /> Approve
                            </button>
                            <button
                              onClick={() => {
                                const notes = prompt('Rejection reason:');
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
                              <XCircle className="w-3 h-3" /> Reject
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
                  <CardTitle className="text-lg">Generation History</CardTitle>
                </CardHeader>
                <CardContent>
                  {(allAudits as GenerationAudit[]).length === 0 ? (
                    <p className="text-center py-8 text-gray-500">No generations logged yet.</p>
                  ) : (
                    <div className="overflow-x-auto">
                      <table className="w-full text-sm">
                        <thead>
                          <tr className="border-b dark:border-gray-700">
                            <th className="text-start py-2 px-2">#</th>
                            <th className="text-start py-2 px-2">Model</th>
                            <th className="text-start py-2 px-2">Status</th>
                            <th className="text-start py-2 px-2">Score</th>
                            <th className="text-start py-2 px-2">Time</th>
                            <th className="text-start py-2 px-2">Date</th>
                          </tr>
                        </thead>
                        <tbody>
                          {(allAudits as GenerationAudit[]).map((audit) => (
                            <tr
                              key={audit.id}
                              className="border-b dark:border-gray-800 hover:bg-gray-50 dark:hover:bg-gray-800"
                            >
                              <td className="py-2 px-2">{audit.id}</td>
                              <td className="py-2 px-2 font-mono text-xs">
                                {audit.model_id.split('.').pop()}
                              </td>
                              <td className="py-2 px-2">
                                <span
                                  className={`px-2 py-0.5 rounded text-xs ${statusColor(audit.status)}`}
                                >
                                  {audit.status.replace('_', ' ')}
                                </span>
                              </td>
                              <td className="py-2 px-2">{audit.quality_score ?? '-'}</td>
                              <td className="py-2 px-2">{audit.generation_time_ms}ms</td>
                              <td className="py-2 px-2 text-gray-500">
                                {new Date(audit.created_at).toLocaleDateString()}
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
