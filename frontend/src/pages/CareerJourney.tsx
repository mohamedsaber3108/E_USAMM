/**
 * Career Journey Page
 * 
 * A structured progression through a professional specialization.
 * User experiences a complete career arc (e.g., Junior → Mid → Senior Performance Marketer)
 * across multiple weeks with interconnected simulations.
 */

import { useState, useEffect } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { motion } from 'framer-motion';
import { useTranslation } from 'react-i18next';
import api from '../api/client';
import { Calendar, Clock, Trophy, CheckCircle, Lock, Play } from 'lucide-react';

interface JourneySimulation {
  week: number;
  day: number;
  simulation_slug: string;
  simulation_title: string;
  required: boolean;
  description: string;
  completed: boolean;
  score?: number;
  unlocked: boolean;
}

interface CareerJourneyData {
  id: number;
  specialization: {
    name: string;
    domain: string;
  };
  title: string;
  description: string;
  total_weeks: number;
  estimated_hours: number;
  xp_total: number;
  simulations: JourneySimulation[];
  user_progress: {
    current_week: number;
    completed_count: number;
    total_xp_earned: number;
    started_at: string;
  };
}

export default function CareerJourney() {
  const { sequenceId } = useParams<{ sequenceId: string }>();
  const navigate = useNavigate();
  const { t } = useTranslation();
  const [journey, setJourney] = useState<CareerJourneyData | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    api.get(`/simulations/sequences/${sequenceId}/`)
      .then((res) => {
        setJourney(res.data);
        setLoading(false);
      })
      .catch((err) => {
        console.error('Failed to load journey:', err);
        setLoading(false);
      });
  }, [sequenceId]);

  if (loading) {
    return (
      <div className="min-h-screen bg-gray-50 dark:bg-gray-900 flex items-center justify-center">
        <div className="text-center">
          <div className="animate-spin rounded-full h-16 w-16 border-b-2 border-blue-600 mx-auto mb-4" />
          <p className="text-gray-600 dark:text-gray-400">{t('careerJourney.loading')}</p>
        </div>
      </div>
    );
  }

  if (!journey) {
    return (
      <div className="min-h-screen bg-gray-50 dark:bg-gray-900 flex items-center justify-center">
        <div className="text-center">
          <h2 className="text-2xl font-bold text-gray-900 dark:text-white mb-4">{t('careerJourney.notFound')}</h2>
          <button
            onClick={() => navigate('/simulations')}
            className="px-6 py-3 bg-blue-600 text-white rounded-lg hover:bg-blue-700"
          >
            {t('careerJourney.backToSimulations')}
          </button>
        </div>
      </div>
    );
  }

  // Group simulations by week
  const simulationsByWeek = journey.simulations.reduce((acc, sim) => {
    if (!acc[sim.week]) acc[sim.week] = [];
    acc[sim.week].push(sim);
    return acc;
  }, {} as Record<number, JourneySimulation[]>);

  return (
    <div className="min-h-screen bg-gray-50 dark:bg-gray-900 py-12">
      <div className="container mx-auto px-4 max-w-6xl">
        {/* Journey Header */}
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          className="mb-12"
        >
          <div className="bg-gradient-to-r from-blue-600 to-purple-600 rounded-2xl p-8 text-white">
            <div className="flex items-start justify-between">
              <div>
                <div className="text-sm font-medium opacity-90 mb-2">
                  {journey.specialization.domain} → {journey.specialization.name}
                </div>
                <h1 className="text-4xl font-bold mb-4">{journey.title}</h1>
                <p className="text-lg opacity-90 max-w-3xl">{journey.description}</p>
              </div>
            </div>

            {/* Stats */}
            <div className="grid grid-cols-2 md:grid-cols-4 gap-4 mt-8">
              <div className="bg-white/10 rounded-lg p-4">
                <div className="flex items-center gap-2 mb-1">
                  <Calendar className="w-5 h-5" />
                  <span className="text-sm opacity-80">{t('careerJourney.duration')}</span>
                </div>
                <div className="text-2xl font-bold">{t('careerJourney.weeks', { count: journey.total_weeks })}</div>
              </div>
              <div className="bg-white/10 rounded-lg p-4">
                <div className="flex items-center gap-2 mb-1">
                  <Clock className="w-5 h-5" />
                  <span className="text-sm opacity-80">{t('careerJourney.timeInvestment')}</span>
                </div>
                <div className="text-2xl font-bold">{t('careerJourney.hours', { count: journey.estimated_hours })}</div>
              </div>
              <div className="bg-white/10 rounded-lg p-4">
                <div className="flex items-center gap-2 mb-1">
                  <Trophy className="w-5 h-5" />
                  <span className="text-sm opacity-80">{t('careerJourney.totalXp')}</span>
                </div>
                <div className="text-2xl font-bold">{journey.xp_total.toLocaleString()}</div>
              </div>
              <div className="bg-white/10 rounded-lg p-4">
                <div className="flex items-center gap-2 mb-1">
                  <CheckCircle className="w-5 h-5" />
                  <span className="text-sm opacity-80">{t('careerJourney.progress')}</span>
                </div>
                <div className="text-2xl font-bold">
                  {journey.user_progress.completed_count}/{journey.simulations.length}
                </div>
              </div>
            </div>
          </div>
        </motion.div>

        {/* Week-by-Week Progression */}
        <div className="space-y-8">
          {Object.entries(simulationsByWeek)
            .sort(([a], [b]) => Number(a) - Number(b))
            .map(([weekNum, sims]) => {
              const weekNumber = Number(weekNum);
              const isCurrentWeek = weekNumber === journey.user_progress.current_week;
              const isCompletedWeek = weekNumber < journey.user_progress.current_week;
              const isLockedWeek = weekNumber > journey.user_progress.current_week;

              return (
                <motion.div
                  key={weekNum}
                  initial={{ opacity: 0, x: -20 }}
                  animate={{ opacity: 1, x: 0 }}
                  transition={{ delay: weekNumber * 0.1 }}
                  className={`bg-white dark:bg-gray-800 rounded-xl border-2 overflow-hidden ${
                    isCurrentWeek
                      ? 'border-blue-500 shadow-lg shadow-blue-500/20'
                      : isCompletedWeek
                      ? 'border-green-500/30'
                      : 'border-gray-200 dark:border-gray-700'
                  }`}
                >
                  {/* Week Header */}
                  <div
                    className={`px-6 py-4 ${
                      isCurrentWeek
                        ? 'bg-blue-50 dark:bg-blue-900/20'
                        : isCompletedWeek
                        ? 'bg-green-50 dark:bg-green-900/20'
                        : 'bg-gray-50 dark:bg-gray-800'
                    }`}
                  >
                    <div className="flex items-center justify-between">
                      <h3 className="text-xl font-bold text-gray-900 dark:text-white flex items-center gap-3">
                        {isCompletedWeek && (
                          <CheckCircle className="w-6 h-6 text-green-600" />
                        )}
                        {isCurrentWeek && (
                          <div className="w-6 h-6 rounded-full bg-blue-600 flex items-center justify-center">
                            <span className="text-white text-xs font-bold">!</span>
                          </div>
                        )}
                        {isLockedWeek && <Lock className="w-6 h-6 text-gray-400" />}
                        {t('careerJourney.weekN', { n: weekNumber })}
                      </h3>
                      <div className="text-sm text-gray-600 dark:text-gray-400">
                        {t('careerJourney.weekComplete', { done: sims.filter((s) => s.completed).length, total: sims.length })}
                      </div>
                    </div>
                  </div>

                  {/* Simulations in Week */}
                  <div className="p-6 space-y-4">
                    {sims.map((sim) => (
                      <div
                        key={sim.simulation_slug}
                        className={`border rounded-lg p-4 transition-all ${
                          sim.completed
                            ? 'border-green-500/50 bg-green-50 dark:bg-green-900/10'
                            : sim.unlocked
                            ? 'border-gray-300 dark:border-gray-600 hover:border-blue-500 hover:shadow-md'
                            : 'border-gray-200 dark:border-gray-700 opacity-60'
                        }`}
                      >
                        <div className="flex items-start justify-between">
                          <div className="flex-1">
                            <div className="flex items-center gap-2 mb-2">
                              {sim.completed && (
                                <CheckCircle className="w-5 h-5 text-green-600" />
                              )}
                              {!sim.completed && sim.unlocked && (
                                <Play className="w-5 h-5 text-blue-600" />
                              )}
                              {!sim.unlocked && (
                                <Lock className="w-5 h-5 text-gray-400" />
                              )}
                              <h4 className="font-semibold text-gray-900 dark:text-white">
                                {t('careerJourney.dayTitle', { day: sim.day, title: sim.simulation_title })}
                              </h4>
                              {sim.required && (
                                <span className="text-xs bg-red-100 text-red-700 px-2 py-0.5 rounded">
                                  {t('careerJourney.required')}
                                </span>
                              )}
                            </div>
                            <p className="text-sm text-gray-600 dark:text-gray-400">
                              {sim.description}
                            </p>
                            {sim.completed && sim.score !== undefined && (
                              <div className="mt-2 text-sm text-green-700 dark:text-green-400">
                                {t('careerJourney.score', { score: sim.score })}
                              </div>
                            )}
                          </div>
                          <div>
                            {sim.unlocked && !sim.completed && (
                              <button
                                onClick={() =>
                                  navigate(`/simulations/play/${sim.simulation_slug}`)
                                }
                                className="px-4 py-2 bg-blue-600 hover:bg-blue-700 text-white rounded-lg font-medium transition-colors flex items-center gap-2"
                              >
                                <Play className="w-4 h-4" />
                                {t('careerJourney.start')}
                              </button>
                            )}
                            {sim.completed && (
                              <button
                                onClick={() =>
                                  navigate(`/simulations/play/${sim.simulation_slug}`)
                                }
                                className="px-4 py-2 bg-gray-200 hover:bg-gray-300 dark:bg-gray-700 dark:hover:bg-gray-600 text-gray-900 dark:text-white rounded-lg font-medium transition-colors"
                              >
                                {t('careerJourney.replay')}
                              </button>
                            )}
                          </div>
                        </div>
                      </div>
                    ))}
                  </div>
                </motion.div>
              );
            })}
        </div>
      </div>
    </div>
  );
}