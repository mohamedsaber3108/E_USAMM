import { useState } from 'react';
import { Lightbulb, X } from 'lucide-react';
import { motion, AnimatePresence } from 'framer-motion';
import { useLanguage } from '../../contexts/LanguageContext';

interface HintButtonProps {
  sessionId: number;
  taskId: number;
  onHintUsed?: () => void;
}

export const HintButton: React.FC<HintButtonProps> = ({ sessionId, taskId, onHintUsed }) => {
  const { t } = useLanguage();
  const [showHintModal, setShowHintModal] = useState(false);
  const [hintLevel, setHintLevel] = useState(1);
  const [hint, setHint] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  const requestHint = async (level: number) => {
    setLoading(true);
    setHintLevel(level);

    try {
      const response = await fetch(`/api/v1/simulations/dynamic/${sessionId}/hint/`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        credentials: 'include',
        body: JSON.stringify({ task_id: taskId, hint_level: level })
      });

      if (!response.ok) {
        throw new Error('Failed to get hint');
      }

      const data = await response.json();
      setHint(data.hint);
      onHintUsed?.();
    } catch (error) {
      console.error('Hint error:', error);
      setHint('Unable to generate hint at this time. Consider the task requirements and what a senior professional would prioritize.');
    } finally {
      setLoading(false);
    }
  };

  return (
    <>
      {/* Hint Button */}
      <button
        onClick={() => setShowHintModal(true)}
        className="flex items-center gap-2 px-4 py-2 bg-yellow-600 hover:bg-yellow-700 text-white rounded-lg font-semibold transition"
        title="Get a hint from your mentor"
      >
        <Lightbulb className="w-4 h-4" />
        Ask Mentor
      </button>

      {/* Hint Modal */}
      <AnimatePresence>
        {showHintModal && (
          <div className="fixed inset-0 bg-black/60 flex items-center justify-center z-50 p-4">
            <motion.div
              initial={{ scale: 0.9, opacity: 0 }}
              animate={{ scale: 1, opacity: 1 }}
              exit={{ scale: 0.9, opacity: 0 }}
              className="bg-gray-800 rounded-xl p-6 max-w-2xl w-full border border-gray-700"
            >
              {/* Header */}
              <div className="flex items-center justify-between mb-6">
                <div className="flex items-center gap-3">
                  <div className="w-12 h-12 rounded-full bg-yellow-600 flex items-center justify-center">
                    <Lightbulb className="w-6 h-6 text-white" />
                  </div>
                  <div>
                    <h2 className="text-2xl font-bold text-white">Ask Your Mentor</h2>
                    <p className="text-sm text-gray-400">Choose how much guidance you need</p>
                  </div>
                </div>
                <button
                  onClick={() => {
                    setShowHintModal(false);
                    setHint(null);
                  }}
                  className="text-gray-400 hover:text-white transition"
                >
                  <X className="w-6 h-6" />
                </button>
              </div>

              {/* Hint Levels */}
              {!hint && !loading && (
                <div className="space-y-3 mb-6">
                  <button
                    onClick={() => requestHint(1)}
                    className="w-full text-left p-4 bg-gray-700 hover:bg-gray-600 rounded-lg transition border-2 border-transparent hover:border-yellow-600"
                  >
                    <div className="font-semibold text-white mb-1">💡 Subtle Hint</div>
                    <div className="text-sm text-gray-400">A guiding question to help you think</div>
                  </button>

                  <button
                    onClick={() => requestHint(2)}
                    className="w-full text-left p-4 bg-gray-700 hover:bg-gray-600 rounded-lg transition border-2 border-transparent hover:border-yellow-600"
                  >
                    <div className="font-semibold text-white mb-1">💭 Moderate Hint</div>
                    <div className="text-sm text-gray-400">Points to a relevant concept or framework</div>
                  </button>

                  <button
                    onClick={() => requestHint(3)}
                    className="w-full text-left p-4 bg-gray-700 hover:bg-gray-600 rounded-lg transition border-2 border-transparent hover:border-yellow-600"
                  >
                    <div className="font-semibold text-white mb-1">🎯 Direct Hint</div>
                    <div className="text-sm text-gray-400">Suggests a specific approach to consider</div>
                  </button>
                </div>
              )}

              {/* Loading State */}
              {loading && (
                <div className="text-center py-8">
                  <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-yellow-600 mx-auto mb-4"></div>
                  <div className="text-gray-400">Consulting your mentor...</div>
                </div>
              )}

              {/* Hint Display */}
              {hint && !loading && (
                <div className="bg-yellow-900/20 border-2 border-yellow-600/50 rounded-lg p-6 mb-6">
                  <div className="flex items-start gap-3">
                    <Lightbulb className="w-6 h-6 text-yellow-400 flex-shrink-0 mt-1" />
                    <div>
                      <div className="text-sm text-yellow-400 font-semibold mb-2">
                        {hintLevel === 1 && 'Subtle Hint'}
                        {hintLevel === 2 && 'Moderate Hint'}
                        {hintLevel === 3 && 'Direct Hint'}
                      </div>
                      <div className="text-white text-base leading-relaxed">{hint}</div>
                    </div>
                  </div>
                </div>
              )}

              {/* Actions */}
              {hint && (
                <div className="flex gap-3">
                  <button
                    onClick={() => {
                      setShowHintModal(false);
                      setHint(null);
                    }}
                    className="flex-1 px-6 py-3 bg-gray-700 hover:bg-gray-600 text-white rounded-lg font-semibold transition"
                  >
                    Got It!
                  </button>
                  {hintLevel < 3 && (
                    <button
                      onClick={() => requestHint(hintLevel + 1)}
                      className="flex-1 px-6 py-3 bg-yellow-600 hover:bg-yellow-700 text-white rounded-lg font-semibold transition"
                    >
                      Need More Help
                    </button>
                  )}
                </div>
              )}
            </motion.div>
          </div>
        )}
      </AnimatePresence>
    </>
  );
};

export default HintButton;
