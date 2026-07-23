import { Lightbulb, X, TrendingUp } from 'lucide-react';

interface SimulationHUDProps {
  resources: Record<string, number>;
  score: number;
  decisionsMode: number;
  hintsUsed: number;
  currentPhase: any;
  onHint: (level: number) => void;
  onAbandon: () => void;
}

const SimulationHUD = ({
  resources,
  score,
  decisionsMode,
  hintsUsed,
  currentPhase,
  onHint,
  onAbandon,
}: SimulationHUDProps) => {
  return (
    <div className="fixed top-0 left-0 right-0 z-50 bg-gray-900/95 backdrop-blur-md border-b border-gray-800">
      <div className="container mx-auto px-4 py-3">
        <div className="flex items-center justify-between">
          {/* Left: Score & Decisions */}
          <div className="flex items-center gap-6">
            <div className="flex items-center gap-2">
              <TrendingUp className="w-5 h-5 text-blue-500" />
              <div>
                <div className="text-xs text-gray-400">Score</div>
                <div className="text-lg font-bold text-white">{score}</div>
              </div>
            </div>

            <div className="h-8 w-px bg-gray-700" />

            <div>
              <div className="text-xs text-gray-400">Decisions</div>
              <div className="text-lg font-semibold text-gray-300">
                {decisionsMode}
              </div>
            </div>

            {hintsUsed > 0 && (
              <>
                <div className="h-8 w-px bg-gray-700" />
                <div>
                  <div className="text-xs text-gray-400">Hints</div>
                  <div className="text-lg font-semibold text-yellow-400">
                    {hintsUsed}
                  </div>
                </div>
              </>
            )}
          </div>

          {/* Center: Resources */}
          <div className="flex items-center gap-4">
            {Object.entries(resources).map(([key, value]) => {
              // Map resource keys to display info
              const resourceInfo: Record<
                string,
                { label: string; icon: string; color: string }
              > = {
                cash: { label: 'Cash', icon: '💰', color: 'text-green-400' },
                team_morale: {
                  label: 'Morale',
                  icon: '❤️',
                  color: 'text-red-400',
                },
                customer_satisfaction: {
                  label: 'Satisfaction',
                  icon: '⭐',
                  color: 'text-yellow-400',
                },
                board_confidence: {
                  label: 'Board',
                  icon: '🎯',
                  color: 'text-blue-400',
                },
              };

              const info = resourceInfo[key] || {
                label: key,
                icon: '📊',
                color: 'text-gray-400',
              };

              return (
                <div
                  key={key}
                  className="flex items-center gap-2 bg-gray-800/50 px-3 py-2 rounded-lg"
                >
                  <span className="text-lg">{info.icon}</span>
                  <div>
                    <div className="text-xs text-gray-400">{info.label}</div>
                    <div className={`text-sm font-bold ${info.color}`}>
                      {typeof value === 'number' ? Math.round(value) : value}
                      {key.includes('morale') ||
                      key.includes('satisfaction') ||
                      key.includes('confidence')
                        ? '%'
                        : key === 'cash'
                        ? 'mo'
                        : ''}
                    </div>
                  </div>
                </div>
              );
            })}
          </div>

          {/* Right: Actions */}
          <div className="flex items-center gap-3">
            <button
              onClick={() => onHint(1)}
              className="flex items-center gap-2 px-4 py-2 bg-yellow-600 hover:bg-yellow-700 text-white rounded-lg transition"
              title="Request a hint"
            >
              <Lightbulb className="w-4 h-4" />
              <span className="text-sm font-medium">Hint</span>
            </button>

            <button
              onClick={onAbandon}
              className="flex items-center gap-2 px-4 py-2 bg-red-600 hover:bg-red-700 text-white rounded-lg transition"
              title="Abandon simulation"
            >
              <X className="w-4 h-4" />
              <span className="text-sm font-medium">Quit</span>
            </button>
          </div>
        </div>
      </div>
    </div>
  );
};

export default SimulationHUD;
