import { useState } from 'react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { useNavigate } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import { useAuth } from '@/contexts/AuthContext';
import client from '@/api/client';
import { listData } from '@/lib/listData';
import { fmtNumber } from '@/lib/formatAdmin';
import { Bdi } from '@/components/ui/Bdi';
import { DirIcon } from '@/components/ui/DirIcon';
import { Card, CardContent } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import {
  Target,
  Plus,
  Play,
  Pause,
  CheckCircle,
  Copy,
  Users,
  Trophy,
  Calendar,
  Zap,
  ArrowLeft,
  Edit,
  Trash2,
} from 'lucide-react';

interface Challenge {
  id: number;
  title: string;
  title_ar: string;
  description: string;
  icon: string;
  cover_color: string;
  action_type: string;
  target_count: number;
  starts_at: string;
  ends_at: string;
  status: string;
  visibility: string;
  xp_reward: number;
  max_participants: number;
  min_level: number;
  featured: boolean;
  recurrence: string;
  created_at: string;
}

interface Participant {
  id: number;
  username: string;
  progress: number;
  progress_percentage: number;
  status: string;
  joined_at: string;
  completed_at: string | null;
}

const STATUS_COLORS: Record<string, string> = {
  draft: 'bg-gray-100 text-gray-700 border-gray-200',
  scheduled: 'bg-blue-100 text-blue-700 border-blue-200',
  active: 'bg-green-100 text-green-700 border-green-200',
  paused: 'bg-amber-100 text-amber-700 border-amber-200',
  completed: 'bg-purple-100 text-purple-700 border-purple-200',
  cancelled: 'bg-red-100 text-red-700 border-red-200',
};

const ACTION_TYPES = [
  'complete_courses',
  'complete_bundles',
  'complete_roadmap',
  'earn_certificates',
  'reach_xp',
  'maintain_streak',
  'complete_simulations',
  'complete_domain',
  'earn_badges',
  'complete_cards',
  'custom',
];

type FormData = {
  title: string;
  title_ar: string;
  description: string;
  description_ar: string;
  icon: string;
  cover_color: string;
  action_type: string;
  target_count: number;
  starts_at: string;
  ends_at: string;
  status: string;
  visibility: string;
  xp_reward: number;
  max_participants: number;
  min_level: number;
  featured: boolean;
  recurrence: string;
  reward_title: string;
};

const DEFAULT_FORM: FormData = {
  title: '',
  title_ar: '',
  description: '',
  description_ar: '',
  icon: '🏆',
  cover_color: '#0d9488',
  action_type: 'complete_courses',
  target_count: 5,
  starts_at: '',
  ends_at: '',
  status: 'draft',
  visibility: 'public',
  xp_reward: 100,
  max_participants: 0,
  min_level: 0,
  featured: false,
  recurrence: 'none',
  reward_title: '',
};

const INPUT = 'w-full border rounded-lg px-3 py-2 dark:bg-gray-800 dark:border-gray-700';

export default function AdminChallenges() {
  const navigate = useNavigate();
  const { t, i18n } = useTranslation();
  const lang = i18n.language;
  const { user, isLoading: authLoading } = useAuth();
  const queryClient = useQueryClient();
  const [view, setView] = useState<'list' | 'create' | 'edit' | 'participants'>('list');
  const [editId, setEditId] = useState<number | null>(null);
  const [participantsId, setParticipantsId] = useState<number | null>(null);
  const [form, setForm] = useState<FormData>(DEFAULT_FORM);

  const isAdmin = user?.is_staff || user?.is_superuser;

  const actionLabel = (value: string) => {
    if (value === 'complete_courses') return t('adminChallenges.actions.complete_courses');
    if (value === 'complete_bundles') return t('adminChallenges.actions.complete_bundles');
    if (value === 'complete_roadmap') return t('adminChallenges.actions.complete_roadmap');
    if (value === 'earn_certificates') return t('adminChallenges.actions.earn_certificates');
    if (value === 'reach_xp') return t('adminChallenges.actions.reach_xp');
    if (value === 'maintain_streak') return t('adminChallenges.actions.maintain_streak');
    if (value === 'complete_simulations') return t('adminChallenges.actions.complete_simulations');
    if (value === 'complete_domain') return t('adminChallenges.actions.complete_domain');
    if (value === 'earn_badges') return t('adminChallenges.actions.earn_badges');
    if (value === 'complete_cards') return t('adminChallenges.actions.complete_cards');
    if (value === 'custom') return t('adminChallenges.actions.custom');
    return value;
  };

  const statusLabel = (value: string) => {
    if (value === 'draft') return t('adminChallenges.status.draft');
    if (value === 'scheduled') return t('adminChallenges.status.scheduled');
    if (value === 'active') return t('adminChallenges.status.active');
    if (value === 'paused') return t('adminChallenges.status.paused');
    if (value === 'completed') return t('adminChallenges.status.completed');
    if (value === 'cancelled') return t('adminChallenges.status.cancelled');
    return value;
  };

  const { data: challenges = [], isLoading } = useQuery({
    queryKey: ['admin-challenges'],
    queryFn: async () => {
      const res = await client.get('/gamification/admin/global-challenges/');
      return listData<Challenge>(res.data);
    },
    enabled: !!isAdmin,
  });

  const { data: participants = [] } = useQuery({
    queryKey: ['challenge-participants', participantsId],
    queryFn: async () => {
      const res = await client.get(`/gamification/admin/global-challenges/${participantsId}/participants/`);
      return res.data as Participant[];
    },
    enabled: !!participantsId && view === 'participants',
  });

  const createMutation = useMutation({
    mutationFn: (data: FormData) => client.post('/gamification/admin/global-challenges/', data),
    onSuccess: () => { queryClient.invalidateQueries({ queryKey: ['admin-challenges'] }); setView('list'); },
  });

  const updateMutation = useMutation({
    mutationFn: (data: FormData) => client.put(`/gamification/admin/global-challenges/${editId}/`, data),
    onSuccess: () => { queryClient.invalidateQueries({ queryKey: ['admin-challenges'] }); setView('list'); },
  });

  const actionMutation = useMutation({
    mutationFn: ({ id, action }: { id: number; action: string }) =>
      client.post(`/gamification/admin/global-challenges/${id}/${action}/`),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['admin-challenges'] }),
  });

  const deleteMutation = useMutation({
    mutationFn: (id: number) => client.delete(`/gamification/admin/global-challenges/${id}/`),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['admin-challenges'] }),
  });

  if (authLoading) return <div className="p-8 text-center">{t('adminChallenges.loading')}</div>;
  if (!isAdmin) {
    navigate('/');
    return null;
  }

  const openEdit = (c: Challenge) => {
    setEditId(c.id);
    setForm({
      title: c.title,
      title_ar: c.title_ar || '',
      description: c.description,
      description_ar: '',
      icon: c.icon,
      cover_color: c.cover_color,
      action_type: c.action_type,
      target_count: c.target_count,
      starts_at: c.starts_at?.slice(0, 16) || '',
      ends_at: c.ends_at?.slice(0, 16) || '',
      status: c.status,
      visibility: c.visibility,
      xp_reward: c.xp_reward,
      max_participants: c.max_participants,
      min_level: c.min_level,
      featured: c.featured,
      recurrence: c.recurrence,
      reward_title: '',
    });
    setView('edit');
  };

  const openParticipants = (id: number) => {
    setParticipantsId(id);
    setView('participants');
  };

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (view === 'edit') updateMutation.mutate(form);
    else createMutation.mutate(form);
  };

  // Form view
  if (view === 'create' || view === 'edit') {
    const saving = createMutation.isPending || updateMutation.isPending;
    return (
      <div className="container mx-auto px-4 py-8 max-w-3xl">
        <button onClick={() => setView('list')} className="flex items-center gap-2 text-teal-600 hover:text-teal-700 mb-6">
          <DirIcon><ArrowLeft className="w-4 h-4" /></DirIcon> {t('adminChallenges.backToChallenges')}
        </button>
        <h1 className="text-2xl font-bold mb-6">{view === 'edit' ? t('adminChallenges.form.editTitle') : t('adminChallenges.form.createTitle')}</h1>
        <form onSubmit={handleSubmit} className="space-y-6">
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div>
              <label htmlFor="ch-title" className="block text-sm font-medium mb-1">{t('adminChallenges.form.title')}</label>
              <input id="ch-title" className={INPUT} value={form.title} onChange={e => setForm(f => ({ ...f, title: e.target.value }))} required />
            </div>
            <div>
              <label htmlFor="ch-title-ar" className="block text-sm font-medium mb-1">{t('adminChallenges.form.titleAr')}</label>
              <input id="ch-title-ar" dir="rtl" className={INPUT} value={form.title_ar} onChange={e => setForm(f => ({ ...f, title_ar: e.target.value }))} />
            </div>
          </div>
          <div>
            <label htmlFor="ch-desc" className="block text-sm font-medium mb-1">{t('adminChallenges.form.description')}</label>
            <textarea id="ch-desc" className={INPUT} rows={3} value={form.description} onChange={e => setForm(f => ({ ...f, description: e.target.value }))} required />
          </div>
          <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
            <div>
              <label htmlFor="ch-icon" className="block text-sm font-medium mb-1">{t('adminChallenges.form.icon')}</label>
              <input id="ch-icon" className={INPUT} value={form.icon} onChange={e => setForm(f => ({ ...f, icon: e.target.value }))} />
            </div>
            <div>
              <label htmlFor="ch-color" className="block text-sm font-medium mb-1">{t('adminChallenges.form.color')}</label>
              <input id="ch-color" type="color" className="w-full h-10 border rounded-lg cursor-pointer" value={form.cover_color} onChange={e => setForm(f => ({ ...f, cover_color: e.target.value }))} />
            </div>
            <div>
              <label htmlFor="ch-action" className="block text-sm font-medium mb-1">{t('adminChallenges.form.actionType')}</label>
              <select id="ch-action" className={INPUT} value={form.action_type} onChange={e => setForm(f => ({ ...f, action_type: e.target.value }))}>
                {ACTION_TYPES.map(k => <option key={k} value={k}>{actionLabel(k)}</option>)}
              </select>
            </div>
            <div>
              <label htmlFor="ch-target" className="block text-sm font-medium mb-1">{t('adminChallenges.form.targetCount')}</label>
              <input id="ch-target" type="number" min={1} className={INPUT} value={form.target_count} onChange={e => setForm(f => ({ ...f, target_count: +e.target.value }))} required />
            </div>
          </div>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div>
              <label htmlFor="ch-starts" className="block text-sm font-medium mb-1">{t('adminChallenges.form.startsAt')}</label>
              <input id="ch-starts" dir="ltr" type="datetime-local" className={INPUT} value={form.starts_at} onChange={e => setForm(f => ({ ...f, starts_at: e.target.value }))} required />
            </div>
            <div>
              <label htmlFor="ch-ends" className="block text-sm font-medium mb-1">{t('adminChallenges.form.endsAt')}</label>
              <input id="ch-ends" dir="ltr" type="datetime-local" className={INPUT} value={form.ends_at} onChange={e => setForm(f => ({ ...f, ends_at: e.target.value }))} required />
            </div>
          </div>
          <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
            <div>
              <label htmlFor="ch-status" className="block text-sm font-medium mb-1">{t('adminChallenges.form.status')}</label>
              <select id="ch-status" className={INPUT} value={form.status} onChange={e => setForm(f => ({ ...f, status: e.target.value }))}>
                <option value="draft">{t('adminChallenges.status.draft')}</option>
                <option value="scheduled">{t('adminChallenges.status.scheduled')}</option>
                <option value="active">{t('adminChallenges.status.active')}</option>
                <option value="paused">{t('adminChallenges.status.paused')}</option>
                <option value="completed">{t('adminChallenges.status.completed')}</option>
                <option value="cancelled">{t('adminChallenges.status.cancelled')}</option>
              </select>
            </div>
            <div>
              <label htmlFor="ch-visibility" className="block text-sm font-medium mb-1">{t('adminChallenges.form.visibility')}</label>
              <select id="ch-visibility" className={INPUT} value={form.visibility} onChange={e => setForm(f => ({ ...f, visibility: e.target.value }))}>
                <option value="public">{t('adminChallenges.form.visibilityPublic')}</option>
                <option value="enrolled">{t('adminChallenges.form.visibilityEnrolled')}</option>
                <option value="invited">{t('adminChallenges.form.visibilityInvited')}</option>
              </select>
            </div>
            <div>
              <label htmlFor="ch-recurrence" className="block text-sm font-medium mb-1">{t('adminChallenges.form.recurrence')}</label>
              <select id="ch-recurrence" className={INPUT} value={form.recurrence} onChange={e => setForm(f => ({ ...f, recurrence: e.target.value }))}>
                <option value="none">{t('adminChallenges.form.recurrenceNone')}</option>
                <option value="daily">{t('adminChallenges.form.recurrenceDaily')}</option>
                <option value="weekly">{t('adminChallenges.form.recurrenceWeekly')}</option>
                <option value="monthly">{t('adminChallenges.form.recurrenceMonthly')}</option>
              </select>
            </div>
            <div>
              <label htmlFor="ch-xp" className="block text-sm font-medium mb-1">{t('adminChallenges.form.xpReward')}</label>
              <input id="ch-xp" type="number" min={0} className={INPUT} value={form.xp_reward} onChange={e => setForm(f => ({ ...f, xp_reward: +e.target.value }))} />
            </div>
          </div>
          <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
            <div>
              <label htmlFor="ch-max" className="block text-sm font-medium mb-1">{t('adminChallenges.form.maxParticipants')}</label>
              <input id="ch-max" type="number" min={0} className={INPUT} value={form.max_participants} onChange={e => setForm(f => ({ ...f, max_participants: +e.target.value }))} />
              <span className="text-xs text-gray-500">{t('adminChallenges.form.unlimitedHint')}</span>
            </div>
            <div>
              <label htmlFor="ch-level" className="block text-sm font-medium mb-1">{t('adminChallenges.form.minLevel')}</label>
              <input id="ch-level" type="number" min={0} className={INPUT} value={form.min_level} onChange={e => setForm(f => ({ ...f, min_level: +e.target.value }))} />
            </div>
            <div>
              <label htmlFor="ch-reward" className="block text-sm font-medium mb-1">{t('adminChallenges.form.rewardTitle')}</label>
              <input id="ch-reward" className={INPUT} value={form.reward_title} onChange={e => setForm(f => ({ ...f, reward_title: e.target.value }))} placeholder={t('adminChallenges.form.rewardPlaceholder')} />
            </div>
            <div className="flex items-end pb-2">
              <label className="flex items-center gap-2 cursor-pointer">
                <input type="checkbox" checked={form.featured} onChange={e => setForm(f => ({ ...f, featured: e.target.checked }))} className="w-4 h-4 rounded" />
                <span className="text-sm font-medium">{t('adminChallenges.form.featured')}</span>
              </label>
            </div>
          </div>
          <div className="flex gap-3">
            <button type="submit" disabled={saving} className="px-6 py-2 bg-teal-600 text-white rounded-lg hover:bg-teal-700 disabled:opacity-50">
              {saving ? t('adminChallenges.form.saving') : view === 'edit' ? t('adminChallenges.form.update') : t('adminChallenges.form.create')}
            </button>
            <button type="button" onClick={() => setView('list')} className="px-6 py-2 border rounded-lg hover:bg-gray-50 dark:hover:bg-gray-800">{t('adminChallenges.form.cancel')}</button>
          </div>
        </form>
      </div>
    );
  }

  // Participants view
  if (view === 'participants') {
    const challenge = challenges.find(c => c.id === participantsId);
    return (
      <div className="container mx-auto px-4 py-8 max-w-4xl">
        <button onClick={() => setView('list')} className="flex items-center gap-2 text-teal-600 hover:text-teal-700 mb-6">
          <DirIcon><ArrowLeft className="w-4 h-4" /></DirIcon> {t('adminChallenges.backToChallenges')}
        </button>
        <h1 className="text-2xl font-bold mb-2">{t('adminChallenges.participants.title')}: <Bdi>{challenge?.title}</Bdi></h1>
        <p className="text-gray-500 mb-6">{t('adminChallenges.participants.count', { n: fmtNumber(participants.length, lang) })}</p>
        <div className="overflow-x-auto">
          <table className="w-full border-collapse">
            <thead>
              <tr className="border-b dark:border-gray-700">
                <th className="text-start py-3 px-4 font-semibold">#</th>
                <th className="text-start py-3 px-4 font-semibold">{t('adminChallenges.participants.user')}</th>
                <th className="text-end py-3 px-4 font-semibold">{t('adminChallenges.participants.progress')}</th>
                <th className="text-end py-3 px-4 font-semibold">{t('adminChallenges.participants.status')}</th>
                <th className="text-end py-3 px-4 font-semibold">{t('adminChallenges.participants.joined')}</th>
              </tr>
            </thead>
            <tbody>
              {participants.map((p, i) => (
                <tr key={p.id} className="border-b dark:border-gray-800 hover:bg-gray-50 dark:hover:bg-gray-800/50">
                  <td className="py-3 px-4 text-gray-500"><Bdi>{fmtNumber(i + 1, lang)}</Bdi></td>
                  <td className="py-3 px-4 font-medium"><Bdi>{p.username}</Bdi></td>
                  <td className="py-3 px-4 text-end">
                    <div className="flex items-center justify-end gap-2">
                      <div className="w-24 bg-gray-200 dark:bg-gray-700 rounded-full h-2">
                        <div className="bg-teal-500 h-2 rounded-full" style={{ width: `${Math.min(100, p.progress_percentage)}%` }} />
                      </div>
                      <span className="text-sm"><Bdi dir="ltr">{fmtNumber(p.progress_percentage, lang)}%</Bdi></span>
                    </div>
                  </td>
                  <td className="py-3 px-4 text-end">
                    <Badge variant="outline" className={STATUS_COLORS[p.status] || ''}>{statusLabel(p.status)}</Badge>
                  </td>
                  <td className="py-3 px-4 text-end text-sm text-gray-500">
                    <Bdi>{new Date(p.joined_at).toLocaleDateString()}</Bdi>
                  </td>
                </tr>
              ))}
              {participants.length === 0 && (
                <tr><td colSpan={5} className="py-8 text-center text-gray-500">{t('adminChallenges.participants.empty')}</td></tr>
              )}
            </tbody>
          </table>
        </div>
      </div>
    );
  }

  // List view
  return (
    <div className="container mx-auto px-4 py-8">
      <div className="flex items-center justify-between mb-8">
        <div>
          <button onClick={() => navigate('/admin')} className="flex items-center gap-2 text-teal-600 hover:text-teal-700 mb-2">
            <DirIcon><ArrowLeft className="w-4 h-4" /></DirIcon> {t('adminChallenges.backToAdmin')}
          </button>
          <h1 className="text-3xl font-bold flex items-center gap-2">
            <Target className="w-8 h-8 text-teal-600" />
            {t('adminChallenges.title')}
          </h1>
          <p className="text-gray-500 mt-1">{t('adminChallenges.total', { n: fmtNumber(challenges.length, lang) })}</p>
        </div>
        <button
          onClick={() => { setForm(DEFAULT_FORM); setView('create'); }}
          className="flex items-center gap-2 px-4 py-2 bg-teal-600 text-white rounded-lg hover:bg-teal-700"
        >
          <Plus className="w-4 h-4" /> {t('adminChallenges.new')}
        </button>
      </div>

      {isLoading ? (
        <div className="text-center py-12 text-gray-500">{t('adminChallenges.loadingList')}</div>
      ) : challenges.length === 0 ? (
        <Card>
          <CardContent className="py-12 text-center">
            <Trophy className="w-12 h-12 text-gray-300 mx-auto mb-3" />
            <p className="text-gray-500">{t('adminChallenges.empty')}</p>
          </CardContent>
        </Card>
      ) : (
        <div className="grid gap-4">
          {challenges.map(c => (
            <Card key={c.id} className="hover:shadow-md transition-shadow">
              <CardContent className="py-4">
                <div className="flex items-center gap-4">
                  <div className="text-3xl">{c.icon}</div>
                  <div className="flex-1 min-w-0">
                    <div className="flex items-center gap-2 mb-1">
                      <h3 className="font-semibold truncate"><Bdi>{lang.startsWith('ar') && c.title_ar ? c.title_ar : c.title}</Bdi></h3>
                      <Badge variant="outline" className={STATUS_COLORS[c.status] || ''}>{statusLabel(c.status)}</Badge>
                      {c.featured && <Badge className="bg-amber-100 text-amber-700 border-amber-200">{t('adminChallenges.form.featured')}</Badge>}
                    </div>
                    <div className="flex items-center gap-4 text-sm text-gray-500">
                      <span className="flex items-center gap-1"><Target className="w-3 h-3" />{actionLabel(c.action_type)} × <Bdi>{fmtNumber(c.target_count, lang)}</Bdi></span>
                      <span className="flex items-center gap-1"><Zap className="w-3 h-3" /><Bdi>{fmtNumber(c.xp_reward, lang)}</Bdi> {t('adminChallenges.xp')}</span>
                      <span className="flex items-center gap-1"><Calendar className="w-3 h-3" /><Bdi>{new Date(c.starts_at).toLocaleDateString()}</Bdi> {lang.startsWith('ar') ? '←' : '→'} <Bdi>{new Date(c.ends_at).toLocaleDateString()}</Bdi></span>
                    </div>
                  </div>
                  <div className="flex items-center gap-1">
                    {c.status === 'draft' && (
                      <button onClick={() => actionMutation.mutate({ id: c.id, action: 'activate' })} className="p-2 rounded-lg hover:bg-green-50 text-green-600" title={t('adminChallenges.activate')} aria-label={t('adminChallenges.activate')}>
                        <Play className="w-4 h-4" />
                      </button>
                    )}
                    {c.status === 'active' && (
                      <button onClick={() => actionMutation.mutate({ id: c.id, action: 'pause' })} className="p-2 rounded-lg hover:bg-amber-50 text-amber-600" title={t('adminChallenges.pause')} aria-label={t('adminChallenges.pause')}>
                        <Pause className="w-4 h-4" />
                      </button>
                    )}
                    {(c.status === 'active' || c.status === 'paused') && (
                      <button onClick={() => actionMutation.mutate({ id: c.id, action: 'complete' })} className="p-2 rounded-lg hover:bg-purple-50 text-purple-600" title={t('adminChallenges.complete')} aria-label={t('adminChallenges.complete')}>
                        <CheckCircle className="w-4 h-4" />
                      </button>
                    )}
                    <button onClick={() => openParticipants(c.id)} className="p-2 rounded-lg hover:bg-blue-50 text-blue-600" title={t('adminChallenges.participantsBtn')} aria-label={t('adminChallenges.participantsBtn')}>
                      <Users className="w-4 h-4" />
                    </button>
                    <button onClick={() => actionMutation.mutate({ id: c.id, action: 'duplicate' })} className="p-2 rounded-lg hover:bg-gray-100 text-gray-600" title={t('adminChallenges.duplicate')} aria-label={t('adminChallenges.duplicate')}>
                      <Copy className="w-4 h-4" />
                    </button>
                    <button onClick={() => openEdit(c)} className="p-2 rounded-lg hover:bg-teal-50 text-teal-600" title={t('adminChallenges.edit')} aria-label={t('adminChallenges.edit')}>
                      <Edit className="w-4 h-4" />
                    </button>
                    {c.status === 'draft' && (
                      <button onClick={() => { if (confirm(t('adminChallenges.confirmDelete'))) deleteMutation.mutate(c.id); }} className="p-2 rounded-lg hover:bg-red-50 text-red-600" title={t('adminChallenges.delete')} aria-label={t('adminChallenges.delete')}>
                        <Trash2 className="w-4 h-4" />
                      </button>
                    )}
                  </div>
                </div>
              </CardContent>
            </Card>
          ))}
        </div>
      )}
    </div>
  );
}
