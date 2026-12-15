import { motion } from 'framer-motion';
import { withSimA11y } from './SimA11y';
import { useTranslation } from 'react-i18next';
import { TrendingUp, TrendingDown, AlertCircle } from 'lucide-react';

interface ConsequenceRevealProps {
  evaluation: {
    score: number;
    consequence_narrative: string;
    impact_summary: string;
    resource_changes?: Record<string, number>;
    feedback_points?: string[];
  };
  maxPhaseScore?: number;
  onContinue: () => void;
}

const ConsequenceReveal = ({ evaluation, maxPhaseScore = 30, onContinue }: ConsequenceRevealProps) => {
  const { t } = useTranslation();
  const scorePercentage = (evaluation.score / (maxPhaseScore || 30)) * 100;

  return (
    <motion.div
      initial={{ opacity: 0, scale: 0.9 }}
      animate={{ opacity: 1, scale: 1 }}
      exit={{ opacity: 0, scale: 0.9 }}
      className="max-w-3xl mx-auto"
    >
      <div className="bg-gradient-to-br from-blue-900/50 to-purple-900/50 backdrop-blur-md rounded-2xl p-8 border border-blue-500/30 shadow-2xl">
        {/* Score Badge */}
        <motion.div
          initial={{ scale: 0 }}
          animate={{ scale: 1 }}
          transition={{ delay: 0.2, type: 'spring' }}
          className="flex justify-center mb-6"
        >
          <div className="relative">
            <div className="w-24 h-24 rounded-full bg-gradient-to-br from-blue-500 to-purple-600 flex items-center justify-center">
              <span className="text-4xl font-bold text-white">
                +{evaluation.score}
              </span>
            </div>
            {scorePercentage >= 80 && (
              <motion.div
                initial={{ scale: 0, rotate: -180 }}
                animate={{ scale: 1, rotate: 0 }}
                transition={{ delay: 0.5 }}
                className="absolute -top-2 -end-2 text-4xl"
              >
                ⭐
              </motion.div>
            )}
          </div>
        </motion.div>

        {/* Consequence Narrative */}
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 0.4 }}
          className="mb-6"
        >
          <h3 className="text-2xl font-bold text-white mb-3">
            {t('consequence.whatHappened', 'What Happened')}
          </h3>
          <p className="text-gray-300 leading-relaxed text-lg">
            {evaluation.consequence_narrative}
          </p>
        </motion.div>

        {/* Impact Summary */}
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 0.6 }}
          className="bg-gray-900/50 rounded-lg p-4 mb-6"
        >
          <div className="flex items-center gap-2 mb-2">
            <AlertCircle className="w-5 h-5 text-blue-400" />
            <span className="text-sm font-semibold text-gray-300 uppercase tracking-wide">
              {t('consequence.keyTakeaway', 'Key Takeaway')}
            </span>
          </div>
          <p className="text-white font-medium">{evaluation.impact_summary}</p>
        </motion.div>

        {/* Resource Changes */}
        {evaluation.resource_changes &&
          Object.keys(evaluation.resource_changes).length > 0 && (
            <motion.div
              initial={{ opacity: 0, y: 20 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ delay: 0.8 }}
              className="mb-6"
            >
              <h4 className="text-lg font-semibold text-gray-300 mb-3">
                {t('consequence.resourceChanges', 'Resource Changes')}
              </h4>
              <div className="grid grid-cols-2 gap-3">
                {Object.entries(evaluation.resource_changes).map(
                  ([resource, change]) => (
                    <div
                      key={resource}
                      className="flex items-center gap-2 bg-gray-800/50 rounded-lg p-3"
                    >
                      {change > 0 ? (
                        <TrendingUp className="w-5 h-5 text-green-400" />
                      ) : (
                        <TrendingDown className="w-5 h-5 text-red-400" />
                      )}
                      <span className="text-gray-300 capitalize">
                        {resource.replace(/_/g, ' ')}
                      </span>
                      <span
                        className={`ms-auto font-bold ${
                          change > 0 ? 'text-green-400' : 'text-red-400'
                        }`}
                      >
                        {change > 0 ? '+' : ''}
                        {change}
                      </span>
                    </div>
                  )
                )}
              </div>
            </motion.div>
          )}

        {/* Feedback Points */}
        {evaluation.feedback_points && evaluation.feedback_points.length > 0 && (
          <motion.div
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ delay: 1 }}
          >
            <h4 className="text-lg font-semibold text-gray-300 mb-3">
              {t('consequence.observations', 'Observations')}
            </h4>
            <ul className="space-y-2">
              {evaluation.feedback_points.map((point, idx) => (
                <li
                  key={idx}
                  className="flex items-start gap-2 text-gray-300 text-sm"
                >
                  <span className="text-blue-400 mt-1">•</span>
                  <span>{point}</span>
                </li>
              ))}
            </ul>
          </motion.div>
        )}

        {/* Continue button */}
        <motion.div
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
          transition={{ delay: 1.5 }}
          className="text-center mt-6"
        >
          <button
            onClick={onContinue}
            className="px-8 py-3 bg-blue-600 hover:bg-blue-700 text-white rounded-lg font-semibold transition"
          >
            {t('consequence.continue', 'Continue to Next Phase')}
          </button>
        </motion.div>
      </div>
    </motion.div>
  );
};

export default withSimA11y(ConsequenceReveal);
