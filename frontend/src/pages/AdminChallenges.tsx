import { useState } from 'react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { useNavigate } from 'react-router-dom';
import { useAuth } from '@/contexts/AuthContext';
import client from '@/api/client';
import { listData } from '@/lib/listData';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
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

const ACTION_LABELS: Record<string, string> = {
  complete_courses: 'Complete Courses',
  complete_bundles: 'Complete Bundles',
  complete_roadmap: 'Complete Roadmap',
  earn_certificates: 'Earn Certificates',
  reach_xp: 'Reach XP Target',
  maintain_streak: 'Maintain Streak',
  complete_simulations: 'Complete Simulations',
  complete_domain: 'Complete Domain',
  earn_badges: 'Earn Badges',
  complete_cards: 'Complete Cards',
  custom: 'Custom',
};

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

export default function AdminChallenges() {
  const navigate = useNavigate();
  const { user, isLoading: authLoading } = useAuth();
  const queryClient = useQueryClient();
  const [view, setView] = useState<'list' | 'create' | 'edit' | 'participants'>('list');
  const [editId, setEditId] = useState<number | null>(null);
  const [participantsId, setParticipantsId] = useState<number | null>(null);
  const [form, setForm] = useState<FormData>(DEFAULT_FORM);

  const isAdmin = user?.is_staff || user?.is_superuser;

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

  if (authLoading) return <div className="p-8 text-center">Loading...</div>;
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
    return (
      <div className="container mx-auto px-4 py-8 max-w-3xl">
        <button onClick={() => setView('list')} className="flex items-center gap-2 text-teal-600 hover:text-teal-700 mb-6">
          <ArrowLeft className="w-4 h-4" /> Back to Challenges
        </button>
        <h1 className="text-2xl font-bold mb-6">{view === 'edit' ? 'Edit' : 'Create'} Challenge</h1>
        <form onSubmit={handleSubmit} className="space-y-6">
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div>
              <label className="block text-sm font-medium mb-1">Title *</label>
              <input className="w-full border rounded-lg px-3 py-2 dark:bg-gray-800 dark:border-gray-700" value={form.title} onChange={e => setForm(f => ({ ...f, title: e.target.value }))} required />
            </div>
            <div>
              <label className="block text-sm font-medium mb-1">Title (Arabic)</label>
              <input className="w-full border rounded-lg px-3 py-2 dark:bg-gray-800 dark:border-gray-700" value={form.title_ar} onChange={e => setForm(f => ({ ...f, title_ar: e.target.value }))} />
            </div>
          </div>
          <div>
            <label className="block text-sm font-medium mb-1">Description *</label>
            <textarea className="w-full border rounded-lg px-3 py-2 dark:bg-gray-800 dark:border-gray-700" rows={3} value={form.description} onChange={e => setForm(f => ({ ...f, description: e.target.value }))} required />
          </div>
          <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
            <div>
              <label className="block text-sm font-medium mb-1">Icon</label>
              <input className="w-full border rounded-lg px-3 py-2 dark:bg-gray-800 dark:border-gray-700" value={form.icon} onChange={e => setForm(f => ({ ...f, icon: e.target.value }))} />
            </div>
            <div>
              <label className="block text-sm font-medium mb-1">Color</label>
              <input type="color" className="w-full h-10 border rounded-lg cursor-pointer" value={form.cover_color} onChange={e => setForm(f => ({ ...f, cover_color: e.target.value }))} />
            </div>
            <div>
              <label className="block text-sm font-medium mb-1">Action Type *</label>
              <select className="w-full border rounded-lg px-3 py-2 dark:bg-gray-800 dark:border-gray-700" value={form.action_type} onChange={e => setForm(f => ({ ...f, action_type: e.target.value }))}>
                {Object.entries(ACTION_LABELS).map(([k, v]) => <option key={k} value={k}>{v}</option>)}
              </select>
            </div>
            <div>
              <label className="block text-sm font-medium mb-1">Target Count *</label>
              <input type="number" min={1} className="w-full border rounded-lg px-3 py-2 dark:bg-gray-800 dark:border-gray-700" value={form.target_count} onChange={e => setForm(f => ({ ...f, target_count: +e.target.value }))} required />
            </div>
          </div>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div>
              <label className="block text-sm font-medium mb-1">Starts At *</label>
              <input type="datetime-local" className="w-full border rounded-lg px-3 py-2 dark:bg-gray-800 dark:border-gray-700" value={form.starts_at} onChange={e => setForm(f => ({ ...f, starts_at: e.target.value }))} required />
            </div>
            <div>
              <label className="block text-sm font-medium mb-1">Ends At *</label>
              <input type="datetime-local" className="w-full border rounded-lg px-3 py-2 dark:bg-gray-800 dark:border-gray-700" value={form.ends_at} onChange={e => setForm(f => ({ ...f, ends_at: e.target.value }))} required />
            </div>
          </div>
          <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
            <div>
              <label className="block text-sm font-medium mb-1">Status</label>
              <select className="w-full border rounded-lg px-3 py-2 dark:bg-gray-800 dark:border-gray-700" value={form.status} onChange={e => setForm(f => ({ ...f, status: e.target.value }))}>
                <option value="draft">Draft</option>
                <option value="scheduled">Scheduled</option>
                <option value="active">Active</option>
                <option value="paused">Paused</option>
                <option value="completed">Completed</option>
                <option value="cancelled">Cancelled</option>
              </select>
            </div>
            <div>
              <label className="block text-sm font-medium mb-1">Visibility</label>
              <select className="w-full border rounded-lg px-3 py-2 dark:bg-gray-800 dark:border-gray-700" value={form.visibility} onChange={e => setForm(f => ({ ...f, visibility: e.target.value }))}>
                <option value="public">Public</option>
                <option value="enrolled">Enrolled Only</option>
                <option value="invited">Invited Only</option>
              </select>
            </div>
            <div>
              <label className="block text-sm font-medium mb-1">Recurrence</label>
              <select className="w-full border rounded-lg px-3 py-2 dark:bg-gray-800 dark:border-gray-700" value={form.recurrence} onChange={e => setForm(f => ({ ...f, recurrence: e.target.value }))}>
                <option value="none">One-time</option>
                <option value="daily">Daily</option>
                <option value="weekly">Weekly</option>
                <option value="monthly">Monthly</option>
              </select>
            </div>
            <div>
              <label className="block text-sm font-medium mb-1">XP Reward *</label>
              <input type="number" min={0} className="w-full border rounded-lg px-3 py-2 dark:bg-gray-800 dark:border-gray-700" value={form.xp_reward} onChange={e => setForm(f => ({ ...f, xp_reward: +e.target.value }))} />
            </div>
          </div>
          <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
            <div>
              <label className="block text-sm font-medium mb-1">Max Participants</label>
              <input type="number" min={0} className="w-full border rounded-lg px-3 py-2 dark:bg-gray-800 dark:border-gray-700" value={form.max_participants} onChange={e => setForm(f => ({ ...f, max_participants: +e.target.value }))} />
              <span className="text-xs text-gray-500">0 = unlimited</span>
            </div>
            <div>
              <label className="block text-sm font-medium mb-1">Min Level</label>
              <input type="number" min={0} className="w-full border rounded-lg px-3 py-2 dark:bg-gray-800 dark:border-gray-700" value={form.min_level} onChange={e => setForm(f => ({ ...f, min_level: +e.target.value }))} />
            </div>
            <div>
              <label className="block text-sm font-medium mb-1">Reward Title</label>
              <input className="w-full border rounded-lg px-3 py-2 dark:bg-gray-800 dark:border-gray-700" value={form.reward_title} onChange={e => setForm(f => ({ ...f, reward_title: e.target.value }))} placeholder="e.g. Champion" />
            </div>
            <div className="flex items-end pb-2">
              <label className="flex items-center gap-2 cursor-pointer">
                <input type="checkbox" checked={form.featured} onChange={e => setForm(f => ({ ...f, featured: e.target.checked }))} className="w-4 h-4 rounded" />
                <span className="text-sm font-medium">Featured</span>
              </label>
            </div>
          </div>
          <div className="flex gap-3">
            <button type="submit" disabled={createMutation.isPending || updateMutation.isPending} className="px-6 py-2 bg-teal-600 text-white rounded-lg hover:bg-teal-700 disabled:opacity-50">
              {(createMutation.isPending || updateMutation.isPending) ? 'Saving...' : view === 'edit' ? 'Update Challenge' : 'Create Challenge'}
            </button>
            <button type="button" onClick={() => setView('list')} className="px-6 py-2 border rounded-lg hover:bg-gray-50 dark:hover:bg-gray-800">Cancel</button>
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
          <ArrowLeft className="w-4 h-4" /> Back to Challenges
        </button>
        <h1 className="text-2xl font-bold mb-2">Participants: {challenge?.title}</h1>
        <p className="text-gray-500 mb-6">{participants.length} participants</p>
        <div className="overflow-x-auto">
          <table className="w-full border-collapse">
            <thead>
              <tr className="border-b dark:border-gray-700">
                <th className="text-start py-3 px-4 font-semibold">#</th>
                <th className="text-start py-3 px-4 font-semibold">User</th>
                <th className="text-end py-3 px-4 font-semibold">Progress</th>
                <th className="text-end py-3 px-4 font-semibold">Status</th>
                <th className="text-end py-3 px-4 font-semibold">Joined</th>
              </tr>
            </thead>
            <tbody>
              {participants.map((p, i) => (
                <tr key={p.id} className="border-b dark:border-gray-800 hover:bg-gray-50 dark:hover:bg-gray-800/50">
                  <td className="py-3 px-4 text-gray-500">{i + 1}</td>
                  <td className="py-3 px-4 font-medium">{p.username}</td>
                  <td className="py-3 px-4 text-end">
                    <div className="flex items-center justify-end gap-2">
                      <div className="w-24 bg-gray-200 dark:bg-gray-700 rounded-full h-2">
                        <div className="bg-teal-500 h-2 rounded-full" style={{ width: `${Math.min(100, p.progress_percentage)}%` }} />
                      </div>
                      <span className="text-sm">{p.progress_percentage}%</span>
                    </div>
                  </td>
                  <td className="py-3 px-4 text-end">
                    <Badge variant="outline" className={STATUS_COLORS[p.status] || ''}>{p.status}</Badge>
                  </td>
                  <td className="py-3 px-4 text-end text-sm text-gray-500">
                    {new Date(p.joined_at).toLocaleDateString()}
                  </td>
                </tr>
              ))}
              {participants.length === 0 && (
                <tr><td colSpan={5} className="py-8 text-center text-gray-500">No participants yet</td></tr>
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
            <ArrowLeft className="w-4 h-4" /> Admin Dashboard
          </button>
          <h1 className="text-3xl font-bold flex items-center gap-2">
            <Target className="w-8 h-8 text-teal-600" />
            Challenge Manager
          </h1>
          <p className="text-gray-500 mt-1">{challenges.length} challenges total</p>
        </div>
        <button
          onClick={() => { setForm(DEFAULT_FORM); setView('create'); }}
          className="flex items-center gap-2 px-4 py-2 bg-teal-600 text-white rounded-lg hover:bg-teal-700"
        >
          <Plus className="w-4 h-4" /> New Challenge
        </button>
      </div>

      {isLoading ? (
        <div className="text-center py-12 text-gray-500">Loading challenges...</div>
      ) : challenges.length === 0 ? (
        <Card>
          <CardContent className="py-12 text-center">
            <Trophy className="w-12 h-12 text-gray-300 mx-auto mb-3" />
            <p className="text-gray-500">No challenges yet. Create your first one!</p>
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
                      <h3 className="font-semibold truncate">{c.title}</h3>
                      <Badge variant="outline" className={STATUS_COLORS[c.status] || ''}>{c.status}</Badge>
                      {c.featured && <Badge className="bg-amber-100 text-amber-700 border-amber-200">Featured</Badge>}
                    </div>
                    <div className="flex items-center gap-4 text-sm text-gray-500">
                      <span className="flex items-center gap-1"><Target className="w-3 h-3" />{ACTION_LABELS[c.action_type]} × {c.target_count}</span>
                      <span className="flex items-center gap-1"><Zap className="w-3 h-3" />{c.xp_reward} XP</span>
                      <span className="flex items-center gap-1"><Calendar className="w-3 h-3" />{new Date(c.starts_at).toLocaleDateString()} → {new Date(c.ends_at).toLocaleDateString()}</span>
                    </div>
                  </div>
                  <div className="flex items-center gap-1">
                    {c.status === 'draft' && (
                      <button onClick={() => actionMutation.mutate({ id: c.id, action: 'activate' })} className="p-2 rounded-lg hover:bg-green-50 text-green-600" title="Activate">
                        <Play className="w-4 h-4" />
                      </button>
                    )}
                    {c.status === 'active' && (
                      <button onClick={() => actionMutation.mutate({ id: c.id, action: 'pause' })} className="p-2 rounded-lg hover:bg-amber-50 text-amber-600" title="Pause">
                        <Pause className="w-4 h-4" />
                      </button>
                    )}
                    {(c.status === 'active' || c.status === 'paused') && (
                      <button onClick={() => actionMutation.mutate({ id: c.id, action: 'complete' })} className="p-2 rounded-lg hover:bg-purple-50 text-purple-600" title="Complete">
                        <CheckCircle className="w-4 h-4" />
                      </button>
                    )}
                    <button onClick={() => openParticipants(c.id)} className="p-2 rounded-lg hover:bg-blue-50 text-blue-600" title="Participants">
                      <Users className="w-4 h-4" />
                    </button>
                    <button onClick={() => actionMutation.mutate({ id: c.id, action: 'duplicate' })} className="p-2 rounded-lg hover:bg-gray-100 text-gray-600" title="Duplicate">
                      <Copy className="w-4 h-4" />
                    </button>
                    <button onClick={() => openEdit(c)} className="p-2 rounded-lg hover:bg-teal-50 text-teal-600" title="Edit">
                      <Edit className="w-4 h-4" />
                    </button>
                    {c.status === 'draft' && (
                      <button onClick={() => { if (confirm('Delete this challenge?')) deleteMutation.mutate(c.id); }} className="p-2 rounded-lg hover:bg-red-50 text-red-600" title="Delete">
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
