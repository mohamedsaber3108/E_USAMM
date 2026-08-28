import { useState } from 'react';
import { motion } from 'framer-motion';
import { Loader2 } from 'lucide-react';

interface NarrativeInterfaceProps {
  narrative: string;
  phase: any;
  onDecision: (decision: any) => void;
  isDeciding: boolean;
}

const NarrativeInterface = ({
  narrative,
  phase,
  onDecision,
  isDeciding,
}: NarrativeInterfaceProps) => {
  const [selectedAction, setSelectedAction] = useState<string | null>(null);

  const handleActionClick = (actionId: string) => {
    if (isDeciding) return;
    setSelectedAction(actionId);
    onDecision({ action_id: actionId });
  };

  if (!phase) {
    return (
      <div className="text-center text-gray-400">
        <Loader2 className="w-8 h-8 animate-spin mx-auto mb-2" />
        <p>Loading phase...</p>
      </div>
    );
  }

  return (
    <motion.div
      initial={{ opacity: 0, y: 20 }}
      animate={{ opacity: 1, y: 0 }}
      className="max-w-4xl mx-auto"
    >
      {/* Phase Title */}
      <div className="mb-6">
        <h2 className="text-3xl font-bold text-white mb-2">{phase.title}</h2>
        <div className="h-1 w-24 bg-gradient-to-r from-blue-500 to-purple-500 rounded-full" />
      </div>

      {/* Narrative Text */}
      <motion.div
        initial={{ opacity: 0 }}
        animate={{ opacity: 1 }}
        transition={{ delay: 0.2 }}
        className="bg-gray-800/50 backdrop-blur-sm rounded-xl p-8 mb-8 border border-gray-700"
      >
        <div className="prose prose-invert max-w-none">
          {narrative.split('\n\n').map((paragraph, idx) => (
            <p key={idx} className="text-gray-300 leading-relaxed mb-4 last:mb-0">
              {paragraph}
            </p>
          ))}
        </div>
      </motion.div>

      {/* Actions */}
      {phase.input_mode === 'choices' && phase.available_actions && (
        <div className="space-y-4">
          <h3 className="text-lg font-semibold text-gray-300 mb-4">
            What will you do?
          </h3>

          {phase.available_actions.map((action: any, idx: number) => (
            <motion.button
              key={action.id}
              initial={{ opacity: 0, x: -20 }}
              animate={{ opacity: 1, x: 0 }}
              transition={{ delay: 0.3 + idx * 0.1 }}
              onClick={() => handleActionClick(action.id)}
              disabled={isDeciding}
              className={`
                w-full text-start p-6 rounded-xl border-2 transition-all
                ${
                  selectedAction === action.id
                    ? 'border-blue-500 bg-blue-500/10'
                    : 'border-gray-700 bg-gray-800/30 hover:border-gray-600 hover:bg-gray-800/50'
                }
                ${isDeciding ? 'opacity-50 cursor-not-allowed' : 'cursor-pointer'}
                backdrop-blur-sm
              `}
            >
              <div className="flex items-start gap-4">
                <div
                  className={`
                  flex-shrink-0 w-10 h-10 rounded-full flex items-center justify-center text-lg font-bold
                  ${
                    selectedAction === action.id
                      ? 'bg-blue-500 text-white'
                      : 'bg-gray-700 text-gray-400'
                  }
                `}
                >
                  {String.fromCharCode(65 + idx)}
                </div>

                <div className="flex-1">
                  <h4 className="text-xl font-semibold text-white mb-2">
                    {action.label}
                  </h4>
                  {action.description && (
                    <p className="text-gray-400 text-sm">{action.description}</p>
                  )}
                </div>

                {isDeciding && selectedAction === action.id && (
                  <Loader2 className="w-6 h-6 animate-spin text-blue-500" />
                )}
              </div>
            </motion.button>
          ))}
        </div>
      )}

      {/* Time limit indicator */}
      {phase.time_limit_seconds && (
        <div className="mt-6 text-center">
          <p className="text-yellow-500 text-sm">
            ⏱️ Time limit: {Math.floor(phase.time_limit_seconds / 60)} minutes
          </p>
        </div>
      )}
    </motion.div>
  );
};

export default NarrativeInterface;
