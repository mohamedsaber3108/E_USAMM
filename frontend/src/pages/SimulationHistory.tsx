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
import { Button } from '@/components/ui/button';

// Status → semantic token styling. Colors carry meaning (success/info/muted/
// destructive), so they map to the platform's semantic tokens rather than a
// raw palette — this keeps dark mode consistent automatically.
const statusConfig: Record<
  SimulationSession['status'],
  { label: string; color: string; bgColor: string }
> = {
  completed: {
    label: 'Completed',
    color: 'text-success',
    bgColor: 'bg-success/10 border-success/30',
  },
  in_progress: {
    label: 'In Progress',
    color: 'text-info',
    bgColor: 'bg-info/10 border-info/30',
  },
  abandoned: {
    label: 'Abandoned',
    color: 'text-muted-foreground',
    bgColor: 'bg-muted border-border',
  },
  timed_out: {
    label: 'Timed Out',
    color: 'text-destructive',
    bgColor: 'bg-destructive/10 border-destructive/30',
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
    <div className="min-h-screen bg-background">
      <div className="max-w-6xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        {/* Header */}
        <motion.div
          initial={{ opacity: 0, y: -20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.5 }}
          className="mb-8"
        >
          <div className="flex items-center gap-3 mb-2">
            <History className="w-8 h-8 text-primary" />
            <h1 className="heading-md text-foreground">
              {t('simHistory.title', 'Simulation History')}
            </h1>
          </div>
          <p className="text-muted-foreground ms-11">
            {t('simHistory.subtitle', 'Review your past simulation sessions and track your progress')}
          </p>
        </motion.div>

        {/* Loading State */}
        {loading && (
          <div className="space-y-4">
            {[1, 2, 3].map((i) => (
              <div
                key={i}
                className="animate-pulse bg-card rounded-xl p-6 border border-border"
              >
                <div className="flex items-center gap-4">
                  <div className="h-5 w-48 bg-muted rounded" />
                  <div className="h-5 w-24 bg-muted rounded" />
                  <div className="flex-1" />
                  <div className="h-5 w-20 bg-muted rounded" />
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
            <AlertCircle className="w-12 h-12 text-destructive mx-auto mb-4" />
            <p className="text-muted-foreground">{error}</p>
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
            <Brain className="w-16 h-16 text-muted-foreground/40 mx-auto mb-4" />
            <h3 className="text-xl font-semibold text-foreground mb-2">
              {t('simHistory.emptyTitle', 'No simulations yet')}
            </h3>
            <p className="text-muted-foreground mb-6 max-w-md mx-auto">
              {t(
                'simHistory.emptyDescription',
                'Start your first simulation to practice real-world scenarios and build your skills.'
              )}
            </p>
            <Button onClick={() => navigate('/simulations')} className="gap-2">
              <Play className="w-4 h-4" />
              {t('simHistory.browseSimulations', 'Browse Simulations')}
            </Button>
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
                  className="bg-card rounded-xl border border-border p-5 hover:shadow-md transition-shadow"
                >
                  <div className="flex flex-col sm:flex-row sm:items-center gap-4">
                    {/* Title and Status */}
                    <div className="flex-1 min-w-0">
                      <h3 className="font-semibold text-foreground truncate">
                        {session.template_title}
                      </h3>
                      <div className="flex flex-wrap items-center gap-3 mt-2 text-sm text-muted-foreground">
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
                          <Trophy className="w-4 h-4 text-warning" />
                          <span className="font-bold text-lg text-foreground">
                            {session.current_score}
                          </span>
                        </div>
                        <span className="text-xs text-muted-foreground">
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
                        <Button
                          size="sm"
                          onClick={() => {
                            if (session.mode === 'dynamic') {
                              navigate(`/simulations/dynamic/${session.id}`);
                            } else {
                              navigate(`/simulations/play/${session.template_slug}`);
                            }
                          }}
                          className="gap-2"
                        >
                          <Play className="w-4 h-4" />
                          {t('simHistory.continue', 'Continue')}
                        </Button>
                      )}
                      {session.status === 'completed' && (
                        <Button
                          size="sm"
                          onClick={() => navigate(`/simulations/result/${session.id}`)}
                          className="gap-2 bg-success text-success-foreground hover:bg-success/90"
                        >
                          <Eye className="w-4 h-4" />
                          {t('simHistory.viewResult', 'View Result')}
                        </Button>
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
