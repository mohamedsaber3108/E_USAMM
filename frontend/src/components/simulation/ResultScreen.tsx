import { useEffect, useState, lazy, Suspense } from 'react';
import { withSimA11y } from './SimA11y';
import { motion } from 'framer-motion';
import { useReducedMotion } from '@/lib/motionData';
import { useTranslation } from 'react-i18next';
import { Link } from 'react-router-dom';
import { simulationService, SimulationResult } from '../../services/simulationService';
import { Trophy, Target, Lightbulb, Clock, RotateCcw, Home, Medal } from 'lucide-react';

const Confetti = lazy(() => import('react-confetti'));

interface ResultScreenProps {
  sessionId: number;
  score: number;
  onRetry: () => void;
  onBackToList: () => void;
}

const ResultScreen = ({
  sessionId,
  score,
  onRetry,
  onBackToList,
}: ResultScreenProps) => {
  const { t } = useTranslation();
  const [result, setResult] = useState<SimulationResult | null>(null);
  const [loading, setLoading] = useState(true);
  const [showConfetti, setShowConfetti] = useState(false);
  const reduceMotion = !!useReducedMotion();

  useEffect(() => {
    const fetchResult = async () => {
      try {
        const data = await simulationService.getResult(sessionId);
        setResult(data);

        // Show confetti for good grades
        if (['A', 'B'].includes(data.final_grade)) {
          setShowConfetti(true);
          setTimeout(() => setShowConfetti(false), 5000);
        }
      } catch (error) {
        console.error('Failed to fetch result:', error);
      } finally {
        setLoading(false);
      }
    };

    fetchResult();
  }, [sessionId]);

  if (loading) {
    return (
      <div className="min-h-screen bg-gray-900 flex items-center justify-center">
        <div className="text-center">
          <div className="w-16 h-16 border-4 border-blue-500 border-t-transparent rounded-full animate-spin mx-auto mb-4" />
          <p className="text-gray-300">{t('result.generating', 'Generating your debrief...')}</p>
        </div>
      </div>
    );
  }

  if (!result) {
    return (
      <div className="min-h-screen bg-gray-900 flex items-center justify-center">
        <div className="text-center">
          <p className="text-red-400 mb-4">{t('result.loadFailed', 'Failed to load result')}</p>
          <button
            onClick={onBackToList}
            className="px-6 py-3 bg-gray-700 text-white rounded-lg hover:bg-gray-600"
          >
            {t('debrief.back', 'Back to Simulations')}
          </button>
        </div>
      </div>
    );
  }

  const gradeColors: Record<string, { bg: string; text: string; border: string }> = {
    A: { bg: 'bg-green-500', text: 'text-green-400', border: 'border-green-500' },
    B: { bg: 'bg-blue-500', text: 'text-blue-400', border: 'border-blue-500' },
    C: { bg: 'bg-yellow-500', text: 'text-yellow-400', border: 'border-yellow-500' },
    D: { bg: 'bg-orange-500', text: 'text-orange-400', border: 'border-orange-500' },
    F: { bg: 'bg-red-500', text: 'text-red-400', border: 'border-red-500' },
  };

  const gradeStyle = gradeColors[result.final_grade] || gradeColors.C;

  return (
    <div className="min-h-screen bg-gradient-to-br from-gray-900 via-gray-800 to-gray-900 py-12">
      {showConfetti && !reduceMotion && (
        <Suspense fallback={null}>
          <Confetti recycle={false} numberOfPieces={500} />
        </Suspense>
      )}

      <div className="container mx-auto px-4 max-w-4xl">
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          className="text-center mb-8"
        >
          <h1 className="text-4xl font-bold text-white mb-2">
            {t('debrief.complete', 'Simulation Complete!')}
          </h1>
          <p className="text-gray-400">{result.template_title}</p>
        </motion.div>

        {/* Grade Display */}
        <motion.div
          initial={{ scale: 0 }}
          animate={{ scale: 1 }}
          transition={{ type: 'spring', delay: 0.2 }}
          className="flex justify-center mb-8"
        >
          <div
            className={`relative w-32 h-32 rounded-full ${gradeStyle.bg} flex items-center justify-center shadow-2xl`}
          >
            <span className="text-6xl font-bold text-white">
              {result.final_grade}
            </span>
            <div
              className={`absolute -bottom-3 -end-3 w-16 h-16 rounded-full bg-gray-900 flex items-center justify-center border-4 ${gradeStyle.border}`}
            >
              <span className="text-2xl font-bold text-white">{result.final_score}</span>
            </div>
          </div>
        </motion.div>

        {/* Stats Grid */}
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 0.4 }}
          className="grid grid-cols-2 md:grid-cols-4 gap-4 mb-8"
        >
          <div className="bg-gray-800/50 backdrop-blur-sm rounded-xl p-4 text-center border border-gray-700">
            <Trophy className="w-8 h-8 text-yellow-400 mx-auto mb-2" />
            <div className="text-2xl font-bold text-white mb-1">
              +{result.xp_awarded}
            </div>
            <div className="text-xs text-gray-400 uppercase">{t('debrief.xpEarned', 'XP Earned')}</div>
          </div>

          <div className="bg-gray-800/50 backdrop-blur-sm rounded-xl p-4 text-center border border-gray-700">
            <Target className="w-8 h-8 text-blue-400 mx-auto mb-2" />
            <div className="text-2xl font-bold text-white mb-1">
              {result.phases_completed}
            </div>
            <div className="text-xs text-gray-400 uppercase">{t('result.phases', 'Phases')}</div>
          </div>

          <div className="bg-gray-800/50 backdrop-blur-sm rounded-xl p-4 text-center border border-gray-700">
            <Clock className="w-8 h-8 text-green-400 mx-auto mb-2" />
            <div className="text-2xl font-bold text-white mb-1">
              {Math.floor(result.time_spent_seconds / 60)}m
            </div>
            <div className="text-xs text-gray-400 uppercase">{t('result.time', 'Time')}</div>
          </div>

          <div className="bg-gray-800/50 backdrop-blur-sm rounded-xl p-4 text-center border border-gray-700">
            <Lightbulb className="w-8 h-8 text-yellow-400 mx-auto mb-2" />
            <div className="text-2xl font-bold text-white mb-1">
              {result.hints_used}
            </div>
            <div className="text-xs text-gray-400 uppercase">{t('result.hints', 'Hints')}</div>
          </div>
        </motion.div>

        {/* AI Debrief */}
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 0.6 }}
          className="bg-gray-800/50 backdrop-blur-sm rounded-xl p-8 mb-8 border border-gray-700"
        >
          {/* Strengths */}
          {result.strengths.length > 0 && (
            <div className="mb-6">
              <h3 className="text-xl font-bold text-green-400 mb-3 flex items-center gap-2">
                <span>✓</span> {t('debrief.strengths', 'Strengths')}
              </h3>
              <ul className="space-y-2">
                {result.strengths.map((strength, idx) => (
                  <li key={idx} className="text-gray-300 flex items-start gap-2">
                    <span className="text-green-400 mt-1">•</span>
                    <span>{strength}</span>
                  </li>
                ))}
              </ul>
            </div>
          )}

          {/* Weaknesses */}
          {result.weaknesses.length > 0 && (
            <div className="mb-6">
              <h3 className="text-xl font-bold text-yellow-400 mb-3 flex items-center gap-2">
                <span>⚠</span> {t('debrief.improvements', 'Areas for Improvement')}
              </h3>
              <ul className="space-y-2">
                {result.weaknesses.map((weakness, idx) => (
                  <li key={idx} className="text-gray-300 flex items-start gap-2">
                    <span className="text-yellow-400 mt-1">•</span>
                    <span>{weakness}</span>
                  </li>
                ))}
              </ul>
            </div>
          )}

          {/* Recommendations */}
          {result.recommendations.length > 0 && (
            <div>
              <h3 className="text-xl font-bold text-blue-400 mb-3 flex items-center gap-2">
                <span>→</span> {t('result.nextSteps', 'Next Steps')}
              </h3>
              <ul className="space-y-2">
                {result.recommendations.map((rec, idx) => (
                  <li key={idx} className="text-gray-300 flex items-start gap-2">
                    <span className="text-blue-400 mt-1">•</span>
                    <span>{rec}</span>
                  </li>
                ))}
              </ul>
            </div>
          )}
        </motion.div>

        {/* Actions */}
        <motion.div
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
          transition={{ delay: 0.8 }}
          className="flex gap-4 justify-center"
        >
          <button
            onClick={onRetry}
            className="flex items-center gap-2 px-8 py-4 bg-blue-600 hover:bg-blue-700 text-white rounded-xl font-semibold transition shadow-lg"
          >
            <RotateCcw className="w-5 h-5" />
            {t('debrief.tryAgain', 'Try Again')}
          </button>

          <button
            onClick={onBackToList}
            className="flex items-center gap-2 px-8 py-4 bg-gray-700 hover:bg-gray-600 text-white rounded-xl font-semibold transition"
          >
            <Home className="w-5 h-5" />
            {t('result.browse', 'Browse Simulations')}
          </button>

          <Link
            to="/leaderboard"
            className="flex items-center gap-2 px-8 py-4 bg-yellow-600 hover:bg-yellow-700 text-white rounded-xl font-semibold transition"
          >
            <Medal className="w-5 h-5" />
            {t('result.leaderboard', 'Leaderboard')}
          </Link>
        </motion.div>
      </div>
    </div>
  );
};

export default withSimA11y(ResultScreen);
