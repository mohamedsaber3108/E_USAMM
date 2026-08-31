import { useState, useEffect } from 'react';
import { useNavigate, Link } from 'react-router-dom';
import { motion } from 'framer-motion';
import { simulationService, SimulationTemplate, SimulationSession } from '../services/simulationService';
import { dynamicSimulationService } from '../services/dynamicSimulationService';
import { Play, Clock, Trophy, TrendingUp, Zap, RotateCcw, History } from 'lucide-react';
import api from '../api/client';
import { useTranslation } from 'react-i18next';
import { useToast } from '@/components/ui/use-toast';
import { SkeletonGrid, SimulationCardSkeleton } from '../components/LoadingSkeletons';

interface Domain {
  id: number;
  name: string;
  slug: string;
}

interface Specialization {
  id: number;
  name: string;
  slug: string;
  domain: number;
}

const Simulations = () => {
  const navigate = useNavigate();
  const { t, i18n } = useTranslation();
  const { toast } = useToast();
  const language = i18n.language;
  const [templates, setTemplates] = useState<SimulationTemplate[]>([]);
  const [domains, setDomains] = useState<Domain[]>([]);
  const [loading, setLoading] = useState(true);
  const [filter, setFilter] = useState<{
    domain?: string;
    specialization?: string;
    difficulty?: string;
    type?: string;
    mode?: 'guided' | 'dynamic';
  }>({});
  const [specializations, setSpecializations] = useState<Specialization[]>([]);
  const [inProgressSessions, setInProgressSessions] = useState<SimulationSession[]>([]);

  useEffect(() => {
    api.get('/domains/').then((res) => {
      setDomains(res.data);
    }).catch(() => {});

    simulationService.getMyHistory().then((sessions) => {
      setInProgressSessions(sessions.filter((s) => s.status === 'in_progress'));
    }).catch(() => {});
  }, []);

  useEffect(() => {
    if (filter.domain) {
      api.get(`/simulations/specializations/?domain=${filter.domain}`)
        .then((res) => setSpecializations(res.data))
        .catch(() => setSpecializations([]));
    } else {
      setSpecializations([]);
    }
  }, [filter.domain]);

  useEffect(() => {
    const fetchTemplates = async () => {
      setLoading(true);
      try {
        const data = await simulationService.getTemplates(filter);
        setTemplates(data);
      } catch (error) {
        console.error('Failed to fetch simulations:', error);
      } finally {
        setLoading(false);
      }
    };

    fetchTemplates();
  }, [filter]);

  const handleStartSimulation = async (template: SimulationTemplate) => {
    if (template.simulation_mode === 'dynamic') {
      try {
        const session = await dynamicSimulationService.startSimulation({
          template_slug: template.slug,
          seniority_level: 'mid',
          language: language as 'en' | 'ar'
        });
        navigate(`/simulations/dynamic/${session.id}`);
      } catch (error: any) {
        console.error('Failed to start dynamic simulation:', error);
        const status = error?.response?.status;
        if (status === 401 || status === 403) {
          toast({ title: t('simulations.loginRequired', 'Please log in to start a simulation.'), variant: 'destructive' });
          navigate('/login');
        } else {
          const msg = error?.response?.data?.error || t('simulations.startFailed', 'Failed to start simulation. Please try again.');
          toast({ title: msg, variant: 'destructive' });
        }
      }
    } else {
      navigate(`/simulations/play/${template.slug}`);
    }
  };

  const difficultyColors: Record<string, string> = {
    beginner: 'bg-green-500/20 text-green-400 border-green-500/30',
    intermediate: 'bg-yellow-500/20 text-yellow-400 border-yellow-500/30',
    advanced: 'bg-red-500/20 text-red-400 border-red-500/30',
  };

  return (
    <div className="min-h-screen bg-gray-50 dark:bg-gray-900" data-tour="simulations">
      <div className="container mx-auto px-4 py-12">
        {/* Header */}
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          className="simulations-intro text-center mb-12"
        >
          <h1 className="text-5xl font-bold text-gray-900 dark:text-white mb-4">
            {t('sim.title')}
          </h1>
          <p className="text-xl text-gray-600 dark:text-gray-400 max-w-3xl mx-auto mb-4">
            {t('sim.subtitle')}
          </p>
          <Link
            to="/simulations/history"
            className="inline-flex items-center gap-2 text-sm text-blue-500 hover:text-blue-400 transition-colors"
          >
            <History className="w-4 h-4" />
            {t('sim.viewHistory', 'View My History')}
          </Link>
        </motion.div>

        {/* Filters */}
        <div className="flex gap-4 mb-8 flex-wrap justify-center">
          <select
            value={filter.domain || ''}
            onChange={(e) =>
              setFilter({ ...filter, domain: e.target.value || undefined })
            }
            className="px-4 py-2 rounded-lg bg-white dark:bg-gray-800 border border-gray-300 dark:border-gray-700 text-gray-900 dark:text-white"
          >
            <option value="">{t('sim.filter.domains')}</option>
            {domains.map((d) => (
              <option key={d.slug} value={d.slug}>
                {d.name}
              </option>
            ))}
          </select>

          {specializations.length > 0 && (
            <select
              value={filter.specialization || ''}
              onChange={(e) =>
                setFilter({ ...filter, specialization: e.target.value || undefined })
              }
              className="px-4 py-2 rounded-lg bg-white dark:bg-gray-800 border border-gray-300 dark:border-gray-700 text-gray-900 dark:text-white"
            >
              <option value="">{t('sim.filter.specializations')}</option>
              {specializations.map((s) => (
                <option key={s.slug} value={s.slug}>
                  {s.name}
                </option>
              ))}
            </select>
          )}

          <select
            value={filter.difficulty || ''}
            onChange={(e) =>
              setFilter({ ...filter, difficulty: e.target.value || undefined })
            }
            className="px-4 py-2 rounded-lg bg-white dark:bg-gray-800 border border-gray-300 dark:border-gray-700 text-gray-900 dark:text-white"
          >
            <option value="">{t('sim.filter.difficulties')}</option>
            <option value="beginner">{t('sim.filter.beginner')}</option>
            <option value="intermediate">{t('sim.filter.intermediate')}</option>
            <option value="advanced">{t('sim.filter.advanced')}</option>
          </select>

          <select
            value={filter.type || ''}
            onChange={(e) =>
              setFilter({ ...filter, type: e.target.value || undefined })
            }
            className="px-4 py-2 rounded-lg bg-white dark:bg-gray-800 border border-gray-300 dark:border-gray-700 text-gray-900 dark:text-white"
          >
            <option value="">{t('sim.filter.types')}</option>
            <option value="scenario">{t('sim.filter.scenario')}</option>
            <option value="debug">{t('sim.filter.debug')}</option>
            <option value="incident">{t('sim.filter.incident')}</option>
            <option value="conversation">{t('sim.filter.negotiation')}</option>
          </select>

          <select
            value={filter.mode || ''}
            onChange={(e) =>
              setFilter({ ...filter, mode: e.target.value as 'guided' | 'dynamic' | undefined })
            }
            className="px-4 py-2 rounded-lg bg-white dark:bg-gray-800 border border-gray-300 dark:border-gray-700 text-gray-900 dark:text-white"
          >
            <option value="">{t('sim.filter.modes')}</option>
            <option value="guided">{t('sim.filter.guided')}</option>
            <option value="dynamic">{t('sim.filter.dynamic')}</option>
          </select>
        </div>

        {/* Loading State */}
        {loading && (
          <SkeletonGrid count={6} CardComponent={SimulationCardSkeleton} />
        )}

        {/* Simulations Grid */}
        {!loading && (
          <motion.div
            className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6"
            variants={{
              hidden: { opacity: 0 },
              show: {
                opacity: 1,
                transition: { staggerChildren: 0.1 }
              }
            }}
            initial="hidden"
            animate="show"
          >
            {templates.map((template, idx) => (
              <motion.div
                key={template.id}
                variants={{
                  hidden: { opacity: 0, y: 20 },
                  show: { opacity: 1, y: 0 }
                }}
                whileHover={{ y: -8, transition: { duration: 0.2, ease: [0.22, 1, 0.36, 1] } }}
                className="bg-white dark:bg-gray-800 rounded-xl overflow-hidden border border-gray-200 dark:border-gray-700 shadow-md hover:shadow-2xl transition-shadow duration-300 group"
              >
                {/* Thumbnail */}
                <div className={`relative h-48 flex items-center justify-center ${
                  template.simulation_mode === 'dynamic'
                    ? 'bg-gradient-to-br from-purple-600 to-pink-600'
                    : 'bg-gradient-to-br from-blue-600 to-purple-600'
                }`}>
                  {template.thumbnail ? (
                    <img
                      src={template.thumbnail}
                      alt={template.title}
                      className="w-full h-full object-cover group-hover:scale-110 transition-transform duration-500"
                    />
                  ) : (
                    <div className="text-white text-6xl opacity-50 group-hover:scale-110 group-hover:opacity-70 transition-all duration-300">
                      {template.simulation_mode === 'dynamic' ? '⚡' : '🎯'}
                    </div>
                  )}

                  {/* Mode Badge */}
                  {template.simulation_mode === 'dynamic' && (
                    <motion.div
                      initial={{ opacity: 0, scale: 0.8 }}
                      animate={{ opacity: 1, scale: 1 }}
                      transition={{ delay: idx * 0.1 + 0.2 }}
                      className="absolute top-3 left-3 px-3 py-1 rounded-full bg-purple-500/90 text-white border border-purple-300/50 text-xs font-semibold uppercase flex items-center gap-1 group-hover:scale-110 transition-transform"
                    >
                      <Zap className="w-3 h-3 group-hover:animate-pulse" />
                      AI-Powered
                    </motion.div>
                  )}

                  {/* Difficulty Badge */}
                  <div
                    className={`absolute top-3 right-3 px-3 py-1 rounded-full border text-xs font-semibold uppercase ${
                      difficultyColors[template.difficulty] ||
                      difficultyColors.intermediate
                    }`}
                  >
                    {template.difficulty}
                  </div>
                </div>

                {/* Content */}
                <div className="p-6">
                  {template.domain_name && (
                    <span className="inline-block px-2 py-0.5 mb-2 text-xs font-medium rounded bg-blue-100 dark:bg-blue-900/30 text-blue-700 dark:text-blue-300">
                      {template.domain_name}
                    </span>
                  )}
                  <Link
                    to={`/simulations/${template.slug}`}
                    className="text-xl font-bold text-gray-900 dark:text-white mb-2 block hover:text-blue-500 dark:hover:text-blue-400 transition-colors"
                  >
                    {template.title}
                  </Link>

                  <p className="text-gray-600 dark:text-gray-400 text-sm mb-4 line-clamp-2">
                    {template.description}
                  </p>

                  {/* Meta Info */}
                  <div className="flex items-center gap-4 text-sm text-gray-500 dark:text-gray-400 mb-4">
                    <div className="flex items-center gap-1">
                      <Clock className="w-4 h-4" />
                      <span>{template.estimated_minutes}min</span>
                    </div>

                    <div className="flex items-center gap-1">
                      <Trophy className="w-4 h-4" />
                      <span>{template.xp_reward} XP</span>
                    </div>

                    {template.completion_count > 0 && (
                      <div className="flex items-center gap-1">
                        <TrendingUp className="w-4 h-4" />
                        <span>{template.completion_count} plays</span>
                      </div>
                    )}
                  </div>

                  {/* Resume or Start Button */}
                  {inProgressSessions.find((s) => s.template === template.id) ? (
                    <motion.button
                      onClick={() => {
                        const session = inProgressSessions.find((s) => s.template === template.id)!;
                        navigate(template.simulation_mode === 'dynamic'
                          ? `/simulations/dynamic/${session.id}`
                          : `/simulations/play/${template.slug}`
                        );
                      }}
                      whileHover={{ scale: 1.02 }}
                      whileTap={{ scale: 0.98 }}
                      className="w-full flex items-center justify-center gap-2 px-6 py-3 text-white rounded-lg font-semibold bg-green-600 hover:bg-green-700 hover:shadow-lg hover:shadow-green-500/50 transition-all duration-200"
                    >
                      <RotateCcw className="w-5 h-5" />
                      {t('sim.continue', 'Continue')}
                    </motion.button>
                  ) : template.simulation_mode !== 'dynamic' && template.phase_count === 0 ? (
                    <div className="w-full flex items-center justify-center gap-2 px-6 py-3 text-gray-400 rounded-lg font-semibold bg-gray-700/50 cursor-not-allowed">
                      <Clock className="w-5 h-5" />
                      {t('sim.comingSoon', 'Coming Soon')}
                    </div>
                  ) : (
                    <motion.button
                      onClick={() => handleStartSimulation(template)}
                      whileHover={{ scale: 1.02 }}
                      whileTap={{ scale: 0.98 }}
                      className={`w-full flex items-center justify-center gap-2 px-6 py-3 text-white rounded-lg font-semibold transition-all duration-200 group/btn ${
                        template.simulation_mode === 'dynamic'
                          ? 'bg-purple-600 hover:bg-purple-700 hover:shadow-lg hover:shadow-purple-500/50'
                          : 'bg-blue-600 hover:bg-blue-700 hover:shadow-lg hover:shadow-blue-500/50'
                      }`}
                    >
                      <Play className="w-5 h-5 group-hover/btn:translate-x-0.5 transition-transform" />
                      {template.simulation_mode === 'dynamic' ? t('sim.start') : t('sim.startSim')}
                    </motion.button>
                  )}
                </div>
              </motion.div>
            ))}
          </motion.div>
        )}

        {/* Empty State */}
        {!loading && templates.length === 0 && (
          <div className="text-center py-12">
            <div className="text-6xl mb-4">🎮</div>
            <h3 className="text-2xl font-bold text-gray-900 dark:text-white mb-2">
              {t('sim.empty')}
            </h3>
            <p className="text-gray-600 dark:text-gray-400">
              {t('sim.emptyHint')}
            </p>
          </div>
        )}
      </div>
    </div>
  );
};

export default Simulations;
