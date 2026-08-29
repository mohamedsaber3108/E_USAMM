import { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import { motion } from 'framer-motion';
import {
  History,
  Clock,
  Trophy,
  Play,
  Eye,
  AlertCircle,
  Timer,
  Brain,
  Lightbulb,
} from 'lucide-react';
import { simulationService, SimulationSession } from '../services/simulationService';

const statusConfig: Record<
  SimulationSession['status'],
  { label: string; color: string; bgColor: string }
> = {
  completed: {
    label: 'Completed',
    color: 'text-green-700 dark:text-green-300',
    bgColor: 'bg-green-100 dark:bg-green-900/40 border-green-200 dark:border-green-700',
  },
  in_progress: {
    label: 'In Progress',
    color: 'text-blue-700 dark:text-blue-300',
    bgColor: 'bg-blue-100 dark:bg-blue-900/40 border-blue-200 dark:border-blue-700',
  },
  abandoned: {
    label: 'Abandoned',
    color: 'text-gray-700 dark:text-gray-300',
    bgColor: 'bg-gray-100 dark:bg-gray-900/40 border-gray-200 dark:border-gray-600',
  },
  timed_out: {
    label: 'Timed Out',
    color: 'text-red-700 dark:text-red-300',
    bgColor: 'bg-red-100 dark:bg-red-900/40 border-red-200 dark:border-red-700',
  },
};

function formatDate(dateStr: string): string {
  const date = new Date(dateStr);
  return date.toLocaleDateString(undefined, {
    year: 'numeric',
    month: 'short',
    day: 'numeric',
  });
}

function formatTime(seconds: number): string {
  if (seconds < 60) return `${seconds}s`;
  const minutes = Math.floor(seconds / 60);
  const remainingSeconds = seconds % 60;
  if (minutes < 60) return `${minutes}m ${remainingSeconds}s`;
  const hours = Math.floor(minutes / 60);
  const remainingMinutes = minutes % 60;
  return `${hours}h ${remainingMinutes}m`;
}

export default function SimulationHistory() {
  const { t } = useTranslation();
  const navigate = useNavigate();
  const [sessions, setSessions] = useState<SimulationSession[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    const fetchHistory = async () => {
      try {
        setLoading(true);
        const data = await simulationService.getMyHistory();
        // Sort by most recent first
        const sorted = [...data].sort(
          (a, b) => new Date(b.started_at).getTime() - new Date(a.started_at).getTime()
        );
        setSessions(sorted);
      } catch (err) {
        setError(t('simHistory.fetchError', 'Failed to load simulation history'));
      } finally {
        setLoading(false);
      }
    };
    fetchHistory();
  }, [t]);

  return (
    <div className="min-h-screen bg-gray-50 dark:bg-gray-900">
      <div className="max-w-6xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        {/* Header */}
        <motion.div
          initial={{ opacity: 0, y: -20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.5 }}
          className="mb-8"
        >
          <div className="flex items-center gap-3 mb-2">
            <History className="w-8 h-8 text-indigo-600 dark:text-indigo-400" />
            <h1 className="text-3xl font-bold text-gray-900 dark:text-white">
              {t('simHistory.title', 'Simulation History')}
            </h1>
          </div>
          <p className="text-gray-600 dark:text-gray-400 ml-11">
            {t('simHistory.subtitle', 'Review your past simulation sessions and track your progress')}
          </p>
        </motion.div>

        {/* Loading State */}
        {loading && (
          <div className="space-y-4">
            {[1, 2, 3].map((i) => (
              <div
                key={i}
                className="animate-pulse bg-white dark:bg-gray-800 rounded-xl p-6 border border-gray-200 dark:border-gray-700"
              >
                <div className="flex items-center gap-4">
                  <div className="h-5 w-48 bg-gray-200 dark:bg-gray-700 rounded" />
                  <div className="h-5 w-24 bg-gray-200 dark:bg-gray-700 rounded" />
                  <div className="flex-1" />
                  <div className="h-5 w-20 bg-gray-200 dark:bg-gray-700 rounded" />
                </div>
              </div>
            ))}
          </div>
        )}

        {/* Error State */}
        {error && !loading && (
          <motion.div
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            className="text-center py-12"
          >
            <AlertCircle className="w-12 h-12 text-red-400 mx-auto mb-4" />
            <p className="text-gray-600 dark:text-gray-400">{error}</p>
          </motion.div>
        )}

        {/* Empty State */}
        {!loading && !error && sessions.length === 0 && (
          <motion.div
            initial={{ opacity: 0, scale: 0.95 }}
            animate={{ opacity: 1, scale: 1 }}
            transition={{ duration: 0.4 }}
            className="text-center py-16"
          >
            <Brain className="w-16 h-16 text-gray-300 dark:text-gray-600 mx-auto mb-4" />
            <h3 className="text-xl font-semibold text-gray-700 dark:text-gray-300 mb-2">
              {t('simHistory.emptyTitle', 'No simulations yet')}
            </h3>
            <p className="text-gray-500 dark:text-gray-400 mb-6 max-w-md mx-auto">
              {t(
                'simHistory.emptyDescription',
                'Start your first simulation to practice real-world scenarios and build your skills.'
              )}
            </p>
            <button
              onClick={() => navigate('/simulations')}
              className="inline-flex items-center gap-2 px-6 py-3 bg-indigo-600 hover:bg-indigo-700 text-white rounded-lg font-medium transition-colors"
            >
              <Play className="w-4 h-4" />
              {t('simHistory.browseSimulations', 'Browse Simulations')}
            </button>
          </motion.div>
        )}

        {/* Sessions List */}
        {!loading && !error && sessions.length > 0 && (
          <div className="space-y-3">
            {sessions.map((session, index) => {
              const status = statusConfig[session.status];
              return (
                <motion.div
                  key={session.id}
                  initial={{ opacity: 0, y: 20 }}
                  animate={{ opacity: 1, y: 0 }}
                  transition={{ duration: 0.3, delay: index * 0.05 }}
                  className="bg-white dark:bg-gray-800 rounded-xl border border-gray-200 dark:border-gray-700 p-5 hover:shadow-md dark:hover:shadow-gray-900/50 transition-shadow"
                >
                  <div className="flex flex-col sm:flex-row sm:items-center gap-4">
                    {/* Title and Status */}
                    <div className="flex-1 min-w-0">
                      <h3 className="font-semibold text-gray-900 dark:text-white truncate">
                        {session.template_title}
                      </h3>
                      <div className="flex flex-wrap items-center gap-3 mt-2 text-sm text-gray-500 dark:text-gray-400">
                        <span className="flex items-center gap-1">
                          <Clock className="w-3.5 h-3.5" />
                          {formatDate(session.started_at)}
                        </span>
                        <span className="flex items-center gap-1">
                          <Timer className="w-3.5 h-3.5" />
                          {formatTime(session.total_time_seconds)}
                        </span>
                        <span className="flex items-center gap-1">
                          <Brain className="w-3.5 h-3.5" />
                          {t('simHistory.decisions', '{{count}} decisions', {
                            count: session.decisions_made,
                          })}
                        </span>
                        {session.hints_used > 0 && (
                          <span className="flex items-center gap-1">
                            <Lightbulb className="w-3.5 h-3.5" />
                            {t('simHistory.hints', '{{count}} hints', {
                              count: session.hints_used,
                            })}
                          </span>
                        )}
                      </div>
                    </div>

                    {/* Score */}
                    <div className="flex items-center gap-3">
                      <div className="text-center">
                        <div className="flex items-center gap-1">
                          <Trophy className="w-4 h-4 text-amber-500" />
                          <span className="font-bold text-lg text-gray-900 dark:text-white">
                            {session.current_score}
                          </span>
                        </div>
                        <span className="text-xs text-gray-500 dark:text-gray-400">
                          {t('simHistory.score', 'Score')}
                        </span>
                      </div>
                    </div>

                    {/* Status Badge */}
                    <span
                      className={`inline-flex items-center px-3 py-1 rounded-full text-xs font-medium border ${status.bgColor} ${status.color}`}
                    >
                      {t(`simHistory.status.${session.status}`, status.label)}
                    </span>

                    {/* Action Button */}
                    <div className="flex-shrink-0">
                      {session.status === 'in_progress' && (
                        <button
                          onClick={() => {
                            if (session.mode === 'dynamic') {
                              navigate(`/simulations/dynamic/${session.id}`);
                            } else {
                              navigate(`/simulations/play/${session.template_slug}`);
                            }
                          }}
                          className="inline-flex items-center gap-2 px-4 py-2 bg-blue-600 hover:bg-blue-700 text-white text-sm rounded-lg font-medium transition-colors"
                        >
                          <Play className="w-4 h-4" />
                          {t('simHistory.continue', 'Continue')}
                        </button>
                      )}
                      {session.status === 'completed' && (
                        <button
                          onClick={() => navigate(`/simulations/result/${session.id}`)}
                          className="inline-flex items-center gap-2 px-4 py-2 bg-green-600 hover:bg-green-700 text-white text-sm rounded-lg font-medium transition-colors"
                        >
                          <Eye className="w-4 h-4" />
                          {t('simHistory.viewResult', 'View Result')}
                        </button>
                      )}
                    </div>
                  </div>
                </motion.div>
              );
            })}
          </div>
        )}
      </div>
    </div>
  );
}
