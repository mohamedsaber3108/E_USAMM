import { useState, useEffect } from 'react';
import { useParams, useNavigate, Link } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import { motion } from 'framer-motion';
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
import { simulationService, SimulationSession } from '../services/simulationService';
import { dynamicSimulationService } from '../services/dynamicSimulationService';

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

const difficultyColors: Record<string, string> = {
  beginner: 'bg-green-500/20 text-green-400 border-green-500/30',
  intermediate: 'bg-yellow-500/20 text-yellow-400 border-yellow-500/30',
  advanced: 'bg-red-500/20 text-red-400 border-red-500/30',
};

const timeModeConfig: Record<string, { color: string; icon: string }> = {
  relaxed: { color: 'text-green-400', icon: 'relaxed' },
  soft: { color: 'text-yellow-400', icon: 'soft' },
  hard: { color: 'text-red-400', icon: 'hard' },
};

const containerVariants = {
  hidden: { opacity: 0 },
  visible: {
    opacity: 1,
    transition: { staggerChildren: 0.1 },
  },
};

const itemVariants = {
  hidden: { opacity: 0, y: 20 },
  visible: { opacity: 1, y: 0, transition: { duration: 0.4, ease: 'easeOut' } },
};

function LoadingSkeleton() {
  return (
    <div className="min-h-screen bg-gray-900 p-8 animate-pulse">
      <div className="container mx-auto max-w-4xl">
        <div className="h-8 w-48 bg-gray-700 rounded mb-8" />
        <div className="h-12 w-3/4 bg-gray-700 rounded mb-4" />
        <div className="h-6 w-full bg-gray-700 rounded mb-2" />
        <div className="h-6 w-2/3 bg-gray-700 rounded mb-8" />
        <div className="grid grid-cols-2 md:grid-cols-4 gap-4 mb-8">
          {[1, 2, 3, 4].map((i) => (
            <div key={i} className="h-24 bg-gray-800 rounded-xl" />
          ))}
        </div>
        <div className="h-48 bg-gray-800 rounded-xl mb-6" />
        <div className="h-32 bg-gray-800 rounded-xl" />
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
        console.error('Failed to load simulation detail:', err);
        setError(err?.message || 'Failed to load simulation details');
      } finally {
        setLoading(false);
      }
    };

    fetchData();
  }, [slug]);

  if (loading) return <LoadingSkeleton />;

  if (error || !template) {
    return (
      <div className="min-h-screen bg-gray-900 flex items-center justify-center">
        <div className="text-center">
          <p className="text-red-400 text-lg mb-4">
            {error || t('simDetail.notFound', 'Simulation not found')}
          </p>
          <button
            onClick={() => navigate('/simulations')}
            className="text-blue-400 hover:underline"
          >
            {t('simDetail.backToList', 'Back to Simulations')}
          </button>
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

  const [starting, setStarting] = useState(false);

  const handleStart = async () => {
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

  return (
    <div className="min-h-screen bg-gray-900 text-white">
      <div className="container mx-auto max-w-4xl px-4 py-8">
        {/* Back navigation */}
        <motion.div
          initial={{ opacity: 0, x: -10 }}
          animate={{ opacity: 1, x: 0 }}
          className="mb-6"
        >
          <button
            onClick={() => navigate('/simulations')}
            className="flex items-center gap-2 text-gray-400 hover:text-white transition-colors"
          >
            <ArrowLeft size={20} />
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
                className={`px-3 py-1 rounded-full text-sm font-medium border ${
                  difficultyColors[template.difficulty] || difficultyColors.beginner
                }`}
              >
                {t(`simDetail.difficulty.${template.difficulty}`, template.difficulty)}
              </span>
              <span className="text-gray-400 text-sm">
                {template.experience_type}
              </span>
            </div>
            <h1 className="text-4xl font-bold mb-4">{template.title}</h1>
            <p className="text-lg text-gray-300 leading-relaxed">
              {template.description}
            </p>
          </motion.div>

          {/* Stats grid */}
          <motion.div
            variants={itemVariants}
            className="grid grid-cols-2 md:grid-cols-4 gap-4 mb-8"
          >
            <div className="bg-gray-800 rounded-xl p-4 border border-gray-700">
              <Clock size={20} className="text-blue-400 mb-2" />
              <p className="text-sm text-gray-400">
                {t('simDetail.estimatedTime', 'Estimated Time')}
              </p>
              <p className="text-lg font-semibold">
                {template.estimated_minutes} {t('simDetail.minutes', 'min')}
              </p>
            </div>
            <div className="bg-gray-800 rounded-xl p-4 border border-gray-700">
              <Zap size={20} className="text-yellow-400 mb-2" />
              <p className="text-sm text-gray-400">
                {t('simDetail.xpReward', 'XP Reward')}
              </p>
              <p className="text-lg font-semibold">{template.xp_reward} XP</p>
            </div>
            <div className="bg-gray-800 rounded-xl p-4 border border-gray-700">
              <Target size={20} className="text-purple-400 mb-2" />
              <p className="text-sm text-gray-400">
                {t('simDetail.passingScore', 'Passing Score')}
              </p>
              <p className="text-lg font-semibold">
                {template.passing_score}/{template.max_score}
              </p>
            </div>
            <div className="bg-gray-800 rounded-xl p-4 border border-gray-700">
              <Timer size={20} className={timeModeConfig[template.time_mode]?.color || 'text-gray-400'} />
              <p className="text-sm text-gray-400">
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
            className="bg-gray-800 rounded-xl p-6 border border-gray-700 mb-8"
          >
            <div className="flex items-center gap-3 mb-2">
              <Trophy size={22} className="text-yellow-400" />
              <h2 className="text-xl font-semibold">
                {t('simDetail.yourBestScore', 'Your Best Score')}
              </h2>
            </div>
            {bestScore !== null ? (
              <div className="flex items-baseline gap-2">
                <span className="text-3xl font-bold text-yellow-400">
                  {bestScore}
                </span>
                <span className="text-gray-400">/ {template.max_score}</span>
                <span className="ml-4 text-sm text-gray-500">
                  ({templateSessions.length}{' '}
                  {t('simDetail.attempts', 'attempt(s)')})
                </span>
              </div>
            ) : (
              <p className="text-gray-400">
                {t('simDetail.notAttempted', 'Not attempted yet')}
              </p>
            )}
          </motion.div>

          {/* Learning Objectives */}
          {template.learning_objectives && template.learning_objectives.length > 0 && (
            <motion.div
              variants={itemVariants}
              className="bg-gray-800 rounded-xl p-6 border border-gray-700 mb-8"
            >
              <div className="flex items-center gap-3 mb-4">
                <BookOpen size={22} className="text-blue-400" />
                <h2 className="text-xl font-semibold">
                  {t('simDetail.learningObjectives', 'Learning Objectives')}
                </h2>
              </div>
              <ul className="space-y-3">
                {template.learning_objectives.map((objective, idx) => (
                  <li key={idx} className="flex items-start gap-3">
                    <Star size={16} className="text-blue-400 mt-1 flex-shrink-0" />
                    <span className="text-gray-300">{objective}</span>
                  </li>
                ))}
              </ul>
            </motion.div>
          )}

          {/* Target Skills */}
          {template.target_skills && template.target_skills.length > 0 && (
            <motion.div
              variants={itemVariants}
              className="bg-gray-800 rounded-xl p-6 border border-gray-700 mb-8"
            >
              <div className="flex items-center gap-3 mb-4">
                <Award size={22} className="text-emerald-400" />
                <h2 className="text-xl font-semibold">
                  {t('simDetail.targetSkills', 'Target Skills')}
                </h2>
              </div>
              <div className="flex flex-wrap gap-2">
                {template.target_skills.map((skill, idx) => (
                  <span
                    key={idx}
                    className="px-3 py-1.5 bg-emerald-500/10 text-emerald-400 border border-emerald-500/30 rounded-full text-sm font-medium"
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
            <button
              onClick={handleStart}
              disabled={starting}
              className="w-full sm:w-auto flex items-center justify-center gap-2 px-8 py-4 bg-blue-600 hover:bg-blue-500 disabled:opacity-50 disabled:cursor-not-allowed text-white font-semibold rounded-xl transition-colors text-lg"
            >
              <Play size={22} />
              {starting
                ? t('simDetail.starting', 'Starting...')
                : t('simDetail.startSimulation', 'Start Simulation')}
            </button>
            <Link
              to="/leaderboard"
              className="w-full sm:w-auto flex items-center justify-center gap-2 px-6 py-4 bg-gray-800 hover:bg-gray-700 text-gray-300 hover:text-white border border-gray-700 rounded-xl transition-colors"
            >
              <Trophy size={20} />
              {t('simDetail.viewLeaderboard', 'View Leaderboard')}
            </Link>
          </motion.div>
        </motion.div>
      </div>
    </div>
  );
}
