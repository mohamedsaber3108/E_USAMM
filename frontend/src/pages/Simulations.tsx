import { useState, useEffect } from 'react';
import { useNavigate, Link } from 'react-router-dom';
import { motion } from 'framer-motion';
import { simulationService, SimulationTemplate, SimulationSession } from '../services/simulationService';
import { dynamicSimulationService } from '../services/dynamicSimulationService';
import { Play, Clock, Trophy, TrendingUp, Zap, RotateCcw, History } from 'lucide-react';
import api from '../api/client';
import V2ScenarioList from '@/features/simplay/V2ScenarioList';
import StakeholderScenarioList from '@/features/simplay/StakeholderScenarioList';
import KindScenarioList from '@/features/simplay/KindScenarioList';
import { useTranslation } from 'react-i18next';
import { useToast } from '@/components/ui/use-toast';
import { SkeletonGrid, SimulationCardSkeleton } from '../components/LoadingSkeletons';
import { Button } from '@/components/ui/button';
import { Badge } from '@/components/ui/badge';
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select';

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

// Radix Select cannot use empty-string values, so we map "all" -> undefined.
const ALL = 'all';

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
        // Non-fatal: show empty state below.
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

  // Difficulty badge styles, aligned with the platform design tokens.
  const difficultyBadgeClass: Record<string, string> = {
    beginner: 'badge-beginner',
    intermediate: 'badge-intermediate',
    advanced: 'badge-advanced',
  };

  const setFilterValue = (key: keyof typeof filter, value: string) => {
    setFilter({ ...filter, [key]: value === ALL ? undefined : value });
  };

  return (
    <div className="min-h-screen bg-background" data-tour="simulations">
      <div className="container mx-auto px-4 py-12">
        {/* Header */}
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          className="simulations-intro text-center mb-12"
        >
          <h1 className="heading-xl text-foreground mb-4">
            {t('sim.title')}
          </h1>
          <p className="body-lg text-muted-foreground max-w-3xl mx-auto mb-4">
            {t('sim.subtitle')}
          </p>
          <Link
            to="/simulations/history"
            className="inline-flex items-center gap-2 text-sm text-primary hover:text-primary/80 transition-colors focus-ring rounded"
          >
            <History className="w-4 h-4" />
            {t('sim.viewHistory', 'View My History')}
          </Link>
        </motion.div>

        <V2ScenarioList />
        <StakeholderScenarioList />
        <KindScenarioList />

        {/* Filters */}
        <div className="flex gap-3 mb-8 flex-wrap justify-center">
          <Select value={filter.domain || ALL} onValueChange={(v) => setFilterValue('domain', v)}>
            <SelectTrigger className="w-[200px]">
              <SelectValue placeholder={t('sim.filter.domains')} />
            </SelectTrigger>
            <SelectContent>
              <SelectItem value={ALL}>{t('sim.filter.domains')}</SelectItem>
              {domains.map((d) => (
                <SelectItem key={d.slug} value={d.slug}>{d.name}</SelectItem>
              ))}
            </SelectContent>
          </Select>

          {specializations.length > 0 && (
            <Select value={filter.specialization || ALL} onValueChange={(v) => setFilterValue('specialization', v)}>
              <SelectTrigger className="w-[200px]">
                <SelectValue placeholder={t('sim.filter.specializations')} />
              </SelectTrigger>
              <SelectContent>
                <SelectItem value={ALL}>{t('sim.filter.specializations')}</SelectItem>
                {specializations.map((s) => (
                  <SelectItem key={s.slug} value={s.slug}>{s.name}</SelectItem>
                ))}
              </SelectContent>
            </Select>
          )}

          <Select value={filter.difficulty || ALL} onValueChange={(v) => setFilterValue('difficulty', v)}>
            <SelectTrigger className="w-[180px]">
              <SelectValue placeholder={t('sim.filter.difficulties')} />
            </SelectTrigger>
            <SelectContent>
              <SelectItem value={ALL}>{t('sim.filter.difficulties')}</SelectItem>
              <SelectItem value="beginner">{t('sim.filter.beginner')}</SelectItem>
              <SelectItem value="intermediate">{t('sim.filter.intermediate')}</SelectItem>
              <SelectItem value="advanced">{t('sim.filter.advanced')}</SelectItem>
            </SelectContent>
          </Select>

          <Select value={filter.type || ALL} onValueChange={(v) => setFilterValue('type', v)}>
            <SelectTrigger className="w-[180px]">
              <SelectValue placeholder={t('sim.filter.types')} />
            </SelectTrigger>
            <SelectContent>
              <SelectItem value={ALL}>{t('sim.filter.types')}</SelectItem>
              <SelectItem value="scenario">{t('sim.filter.scenario')}</SelectItem>
              <SelectItem value="debug">{t('sim.filter.debug')}</SelectItem>
              <SelectItem value="incident">{t('sim.filter.incident')}</SelectItem>
              <SelectItem value="conversation">{t('sim.filter.negotiation')}</SelectItem>
            </SelectContent>
          </Select>

          <Select value={filter.mode || ALL} onValueChange={(v) => setFilterValue('mode', v)}>
            <SelectTrigger className="w-[180px]">
              <SelectValue placeholder={t('sim.filter.modes')} />
            </SelectTrigger>
            <SelectContent>
              <SelectItem value={ALL}>{t('sim.filter.modes')}</SelectItem>
              <SelectItem value="guided">{t('sim.filter.guided')}</SelectItem>
              <SelectItem value="dynamic">{t('sim.filter.dynamic')}</SelectItem>
            </SelectContent>
          </Select>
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
                className="bg-card rounded-2xl overflow-hidden border border-border/60 shadow-md hover:shadow-xl hover:shadow-primary/5 transition-shadow duration-300 group"
              >
                {/* Thumbnail */}
                <div className={`relative h-48 flex items-center justify-center ${
                  template.simulation_mode === 'dynamic'
                    ? 'bg-gradient-to-br from-accent-purple to-primary'
                    : 'bg-gradient-to-br from-primary to-teal-700'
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
                      className="absolute top-3 start-3"
                    >
                      <Badge className="bg-accent-purple/90 text-white border-transparent uppercase flex items-center gap-1">
                        <Zap className="w-3 h-3 group-hover:animate-pulse" />
                        AI-Powered
                      </Badge>
                    </motion.div>
                  )}

                  {/* Difficulty Badge */}
                  <div className="absolute top-3 end-3">
                    <span className={`inline-flex items-center rounded-full px-3 py-1 text-xs font-semibold uppercase ${
                      difficultyBadgeClass[template.difficulty] || difficultyBadgeClass.intermediate
                    }`}>
                      {template.difficulty}
                    </span>
                  </div>
                </div>

                {/* Content */}
                <div className="p-6">
                  {template.domain_name && (
                    <Badge variant="secondary" className="mb-2">
                      {template.domain_name}
                    </Badge>
                  )}
                  <Link
                    to={`/simulations/${template.slug}`}
                    className="text-xl font-bold text-foreground mb-2 block hover:text-primary transition-colors focus-ring rounded"
                  >
                    {template.title}
                  </Link>

                  <p className="text-muted-foreground text-sm mb-4 text-truncate-2">
                    {template.description}
                  </p>

                  {/* Meta Info */}
                  <div className="flex items-center gap-4 text-sm text-muted-foreground mb-4">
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
                    <Button
                      onClick={() => {
                        const session = inProgressSessions.find((s) => s.template === template.id)!;
                        navigate(template.simulation_mode === 'dynamic'
                          ? `/simulations/dynamic/${session.id}`
                          : `/simulations/play/${template.slug}`
                        );
                      }}
                      className="w-full gap-2 bg-success text-success-foreground hover:bg-success/90"
                    >
                      <RotateCcw className="w-5 h-5" />
                      {t('sim.continue', 'Continue')}
                    </Button>
                  ) : template.simulation_mode !== 'dynamic' && template.phase_count === 0 ? (
                    <Button disabled variant="secondary" className="w-full gap-2 cursor-not-allowed">
                      <Clock className="w-5 h-5" />
                      {t('sim.unavailable', 'Not available')}
                    </Button>
                  ) : (
                    <Button
                      onClick={() => handleStartSimulation(template)}
                      className={`w-full gap-2 group/btn ${
                        template.simulation_mode === 'dynamic'
                          ? 'bg-accent-purple text-white hover:bg-accent-purple/90'
                          : ''
                      }`}
                    >
                      <Play className="w-5 h-5 group-hover/btn:translate-x-0.5 transition-transform" />
                      {template.simulation_mode === 'dynamic' ? t('sim.start') : t('sim.startSim')}
                    </Button>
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
            <h3 className="heading-sm text-foreground mb-2">
              {t('sim.empty')}
            </h3>
            <p className="text-muted-foreground">
              {t('sim.emptyHint')}
            </p>
          </div>
        )}
      </div>
    </div>
  );
};

export default Simulations;
