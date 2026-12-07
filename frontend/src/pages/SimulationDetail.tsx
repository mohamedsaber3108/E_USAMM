import { useState, useEffect } from 'react';
import { useParams, useNavigate, Link } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import { motion, type Variants } from 'framer-motion';
import {
  Play,
  Clock,
  Trophy,
  Target,
  Zap,
  BookOpen,
  Timer,
  ArrowLeft,
  Star,
  Award,
} from 'lucide-react';
import client from '@/api/client';
import { briefingPath } from '@/features/simplay/machine';
import { simulationService, SimulationSession } from '../services/simulationService';
import { dynamicSimulationService } from '../services/dynamicSimulationService';
import { Button } from '@/components/ui/button';

interface TemplateDetail {
  id: number;
  slug: string;
  title: string;
  description: string;
  difficulty: 'beginner' | 'intermediate' | 'advanced';
  estimated_minutes: number;
  xp_reward: number;
  learning_objectives: string[];
  target_skills: string[];
  experience_type: string;
  simulation_mode: 'guided' | 'dynamic';
  passing_score: number;
  max_score: number;
  time_mode: 'relaxed' | 'soft' | 'hard';
}

const difficultyBadgeClass: Record<string, string> = {
  beginner: 'badge-beginner',
  intermediate: 'badge-intermediate',
  advanced: 'badge-advanced',
};

const timeModeColor: Record<string, string> = {
  relaxed: 'text-success',
  soft: 'text-warning',
  hard: 'text-destructive',
};

const containerVariants = {
  hidden: { opacity: 0 },
  visible: {
    opacity: 1,
    transition: { staggerChildren: 0.1 },
  },
};

const itemVariants: Variants = {
  hidden: { opacity: 0, y: 20 },
  visible: { opacity: 1, y: 0, transition: { duration: 0.4, ease: 'easeOut' } },
};

function LoadingSkeleton() {
  return (
    <div className="min-h-screen bg-background p-8 animate-pulse">
      <div className="container mx-auto max-w-4xl">
        <div className="h-8 w-48 bg-muted rounded mb-8" />
        <div className="h-12 w-3/4 bg-muted rounded mb-4" />
        <div className="h-6 w-full bg-muted rounded mb-2" />
        <div className="h-6 w-2/3 bg-muted rounded mb-8" />
        <div className="grid grid-cols-2 md:grid-cols-4 gap-4 mb-8">
          {[1, 2, 3, 4].map((i) => (
            <div key={i} className="h-24 bg-card rounded-xl" />
          ))}
        </div>
        <div className="h-48 bg-card rounded-xl mb-6" />
        <div className="h-32 bg-card rounded-xl" />
      </div>
    </div>
  );
}

export default function SimulationDetail() {
  const { slug } = useParams<{ slug: string }>();
  const navigate = useNavigate();
  const { t } = useTranslation();

  const [template, setTemplate] = useState<TemplateDetail | null>(null);
  const [history, setHistory] = useState<SimulationSession[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [starting, setStarting] = useState(false);
  const [hasV2, setHasV2] = useState(false);

  // The new version link shows only when the briefing API answers 200 (flag on, briefing published).
  useEffect(() => {
    if (!slug) return;
    let live = true;
    client
      .get(briefingPath(slug))
      .then(() => live && setHasV2(true))
      .catch(() => live && setHasV2(false));
    return () => {
      live = false;
    };
  }, [slug]);

  useEffect(() => {
    if (!slug) return;

    const fetchData = async () => {
      setLoading(true);
      setError(null);
      try {
        const [templateData, historyData] = await Promise.all([
          simulationService.getTemplate(slug),
          simulationService.getMyHistory(),
        ]);
        setTemplate(templateData);
        setHistory(historyData);
      } catch (err: any) {
        // A v2 scenario has no legacy template (404). If its briefing answers, open the v2 play page.
        if (err?.response?.status === 404) {
          try {
            await client.get(briefingPath(slug));
            navigate(`/simulations/${slug}/play`, { replace: true });
            return;
          } catch {
            /* not a v2 scenario either: show the error below */
          }
        }
        setError(
          err?.response?.status === 404
            ? t('simulationDetail.notAvailable')
            : t('simulationDetail.loadFailed'),
        );
      } finally {
        setLoading(false);
      }
    };

    fetchData();
  }, [slug]);

  const handleStart = async () => {
    if (!template) return;
    if (template.simulation_mode === 'dynamic') {
      setStarting(true);
      try {
        const session = await dynamicSimulationService.startSimulation({
          template_slug: slug!,
          seniority_level: 'mid',
        });
        navigate(`/simulations/dynamic/${session.id}`);
      } catch (err: any) {
        setError(err?.response?.data?.error || 'Failed to start simulation');
        setStarting(false);
      }
    } else {
      navigate(`/simulations/play/${slug}`);
    }
  };

  if (loading) return <LoadingSkeleton />;

  if (error || !template) {
    return (
      <div className="min-h-screen bg-background flex items-center justify-center">
        <div className="text-center">
          <p className="text-destructive text-lg mb-4">
            {error || t('simDetail.notFound', 'Simulation not found')}
          </p>
          <Button variant="link" onClick={() => navigate('/simulations')}>
            {t('simDetail.backToList', 'Back to Simulations')}
          </Button>
        </div>
      </div>
    );
  }

  // Find user's best score for this template
  const templateSessions = history.filter(
    (s) => s.template === template.id && s.status === 'completed'
  );
  const bestScore =
    templateSessions.length > 0
      ? Math.max(...templateSessions.map((s) => s.current_score))
      : null;

  return (
    <div className="min-h-screen bg-background text-foreground">
      <div className="container mx-auto max-w-4xl px-4 py-8">
        {/* Back navigation */}
        <motion.div
          initial={{ opacity: 0, x: -10 }}
          animate={{ opacity: 1, x: 0 }}
          className="mb-6"
        >
          <button
            onClick={() => navigate('/simulations')}
            className="flex items-center gap-2 text-muted-foreground hover:text-foreground transition-colors focus-ring rounded"
          >
            <ArrowLeft size={20} className="rtl:rotate-180" />
            <span>{t('simDetail.backToSimulations', 'Back to Simulations')}</span>
          </button>
        </motion.div>

        {/* Header */}
        <motion.div
          variants={containerVariants}
          initial="hidden"
          animate="visible"
        >
          <motion.div variants={itemVariants} className="mb-6">
            <div className="flex items-center gap-3 mb-3">
              <span
                className={`inline-flex items-center rounded-full px-3 py-1 text-sm font-medium ${
                  difficultyBadgeClass[template.difficulty] || difficultyBadgeClass.beginner
                }`}
              >
                {t(`simDetail.difficulty.${template.difficulty}`, template.difficulty)}
              </span>
              <span className="text-muted-foreground text-sm">
                {template.experience_type}
              </span>
            </div>
            <h1 className="heading-lg mb-4">{template.title}</h1>
            <p className="body-lg text-muted-foreground">
              {template.description}
            </p>
          </motion.div>

          {/* Stats grid */}
          <motion.div
            variants={itemVariants}
            className="grid grid-cols-2 md:grid-cols-4 gap-4 mb-8"
          >
            <div className="bg-card rounded-xl p-4 border border-border">
              <Clock size={20} className="text-info mb-2" />
              <p className="text-sm text-muted-foreground">
                {t('simDetail.estimatedTime', 'Estimated Time')}
              </p>
              <p className="text-lg font-semibold">
                {template.estimated_minutes} {t('simDetail.minutes', 'min')}
              </p>
            </div>
            <div className="bg-card rounded-xl p-4 border border-border">
              <Zap size={20} className="text-warning mb-2" />
              <p className="text-sm text-muted-foreground">
                {t('simDetail.xpReward', 'XP Reward')}
              </p>
              <p className="text-lg font-semibold">{template.xp_reward} XP</p>
            </div>
            <div className="bg-card rounded-xl p-4 border border-border">
              <Target size={20} className="text-accent-purple mb-2" />
              <p className="text-sm text-muted-foreground">
                {t('simDetail.passingScore', 'Passing Score')}
              </p>
              <p className="text-lg font-semibold">
                {template.passing_score}/{template.max_score}
              </p>
            </div>
            <div className="bg-card rounded-xl p-4 border border-border">
              <Timer size={20} className={timeModeColor[template.time_mode] || 'text-muted-foreground'} />
              <p className="text-sm text-muted-foreground">
                {t('simDetail.timeMode', 'Time Mode')}
              </p>
              <p className="text-lg font-semibold capitalize">
                {t(`simDetail.timeModes.${template.time_mode}`, template.time_mode)}
              </p>
            </div>
          </motion.div>

          {/* Best Score */}
          <motion.div
            variants={itemVariants}
            className="bg-card rounded-xl p-6 border border-border mb-8"
          >
            <div className="flex items-center gap-3 mb-2">
              <Trophy size={22} className="text-warning" />
              <h2 className="text-xl font-semibold">
                {t('simDetail.yourBestScore', 'Your Best Score')}
              </h2>
            </div>
            {bestScore !== null ? (
              <div className="flex items-baseline gap-2">
                <span className="text-3xl font-bold text-warning">
                  {bestScore}
                </span>
                <span className="text-muted-foreground">/ {template.max_score}</span>
                <span className="ms-4 text-sm text-muted-foreground/70">
                  ({templateSessions.length}{' '}
                  {t('simDetail.attempts', 'attempt(s)')})
                </span>
              </div>
            ) : (
              <p className="text-muted-foreground">
                {t('simDetail.notAttempted', 'Not attempted yet')}
              </p>
            )}
          </motion.div>

          {/* Learning Objectives */}
          {template.learning_objectives && template.learning_objectives.length > 0 && (
            <motion.div
              variants={itemVariants}
              className="bg-card rounded-xl p-6 border border-border mb-8"
            >
              <div className="flex items-center gap-3 mb-4">
                <BookOpen size={22} className="text-info" />
                <h2 className="text-xl font-semibold">
                  {t('simDetail.learningObjectives', 'Learning Objectives')}
                </h2>
              </div>
              <ul className="space-y-3">
                {template.learning_objectives.map((objective, idx) => (
                  <li key={idx} className="flex items-start gap-3">
                    <Star size={16} className="text-info mt-1 flex-shrink-0" />
                    <span className="text-muted-foreground">{objective}</span>
                  </li>
                ))}
              </ul>
            </motion.div>
          )}

          {/* Target Skills */}
          {template.target_skills && template.target_skills.length > 0 && (
            <motion.div
              variants={itemVariants}
              className="bg-card rounded-xl p-6 border border-border mb-8"
            >
              <div className="flex items-center gap-3 mb-4">
                <Award size={22} className="text-success" />
                <h2 className="text-xl font-semibold">
                  {t('simDetail.targetSkills', 'Target Skills')}
                </h2>
              </div>
              <div className="flex flex-wrap gap-2">
                {template.target_skills.map((skill, idx) => (
                  <span
                    key={idx}
                    className="px-3 py-1.5 bg-success/10 text-success border border-success/30 rounded-full text-sm font-medium"
                  >
                    {skill}
                  </span>
                ))}
              </div>
            </motion.div>
          )}

          {/* Actions */}
          <motion.div
            variants={itemVariants}
            className="flex flex-col sm:flex-row items-center gap-4"
          >
            <Button
              onClick={handleStart}
              disabled={starting}
              size="lg"
              className="w-full sm:w-auto gap-2 text-lg"
            >
              <Play size={22} />
              {starting
                ? t('simDetail.starting', 'Starting...')
                : t('simDetail.startSimulation', 'Start Simulation')}
            </Button>
            {hasV2 && (
              <Button asChild variant="secondary" size="lg" className="w-full sm:w-auto gap-2">
                <Link to={`/simulations/${slug}/play`}>{t('simDetail.tryNewVersion', 'Try the new version')}</Link>
              </Button>
            )}
            <Button asChild variant="outline" size="lg" className="w-full sm:w-auto gap-2">
              <Link to="/leaderboard">
                <Trophy size={20} />
                {t('simDetail.viewLeaderboard', 'View Leaderboard')}
              </Link>
            </Button>
          </motion.div>
        </motion.div>
      </div>
    </div>
  );
}
