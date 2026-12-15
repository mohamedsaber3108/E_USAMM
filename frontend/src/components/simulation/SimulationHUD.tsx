import { Lightbulb, X, TrendingUp } from 'lucide-react';
import { withSimA11y } from './SimA11y';
import { useTranslation } from 'react-i18next';

interface SimulationHUDProps {
  resources: Record<string, number>;
  score: number;
  decisionsMode: number;
  hintsUsed: number;
  currentPhase: any;
  onHint: (level: number) => void;
  onAbandon: () => void;
}

interface ResourceDisplay {
  label: string;
  icon: string;
  color: string;
  unit: 'percent' | 'currency' | 'months' | 'count' | 'none';
}

const RESOURCE_PATTERNS: [RegExp, Omit<ResourceDisplay, 'label'>][] = [
  [/^cash$|^budget$|^revenue$|^funds$/, { icon: '💰', color: 'text-green-400', unit: 'currency' }],
  [/cash_runway|runway/, { icon: '⏳', color: 'text-orange-400', unit: 'months' }],
  [/morale|happiness|wellbeing/, { icon: '❤️', color: 'text-red-400', unit: 'percent' }],
  [/satisfaction|customer_sat/, { icon: '⭐', color: 'text-yellow-400', unit: 'percent' }],
  [/confidence|board|investor/, { icon: '🎯', color: 'text-blue-400', unit: 'percent' }],
  [/trust|reputation|credibility/, { icon: '🤝', color: 'text-purple-400', unit: 'percent' }],
  [/time|hours|deadline/, { icon: '⏱️', color: 'text-cyan-400', unit: 'count' }],
  [/energy|stamina|capacity/, { icon: '⚡', color: 'text-amber-400', unit: 'percent' }],
  [/quality|code_quality|performance/, { icon: '✨', color: 'text-indigo-400', unit: 'percent' }],
  [/risk|debt|technical_debt/, { icon: '⚠️', color: 'text-red-300', unit: 'percent' }],
  [/team|staff|headcount/, { icon: '👥', color: 'text-teal-400', unit: 'count' }],
  [/users|customers|subscribers/, { icon: '👤', color: 'text-sky-400', unit: 'count' }],
  [/progress|completion/, { icon: '📈', color: 'text-emerald-400', unit: 'percent' }],
];

function getResourceDisplay(key: string): ResourceDisplay {
  for (const [pattern, display] of RESOURCE_PATTERNS) {
    if (pattern.test(key)) {
      return { ...display, label: formatLabel(key) };
    }
  }
  return { label: formatLabel(key), icon: '📊', color: 'text-gray-300', unit: 'count' };
}

function formatLabel(key: string): string {
  return key
    .replace(/_/g, ' ')
    .replace(/\b\w/g, (c) => c.toUpperCase())
    .replace(/\s+/g, ' ')
    .trim()
    .slice(0, 14);
}

function formatValue(value: number, unit: ResourceDisplay['unit']): string {
  const rounded = Math.round(value);
  switch (unit) {
    case 'percent':
      return `${rounded}%`;
    case 'currency':
      return rounded >= 1000 ? `$${(rounded / 1000).toFixed(0)}k` : `$${rounded}`;
    case 'months':
      return `${rounded}mo`;
    case 'count':
    case 'none':
    default:
      return `${rounded}`;
  }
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
  const { t } = useTranslation();

  return (
    <div className="fixed top-0 left-0 right-0 z-[65] bg-gray-900/95 backdrop-blur-md border-b border-gray-800">
      <div className="container mx-auto px-4 py-3">
        <div className="flex items-center justify-between">
          {/* Left: Score & Decisions */}
          <div className="flex items-center gap-6">
            <div className="flex items-center gap-2">
              <TrendingUp className="w-5 h-5 text-blue-500" />
              <div>
                <div className="text-xs text-gray-400">{t('simulation.score', 'Score')}</div>
                <div className="text-lg font-bold text-white">{score}</div>
              </div>
            </div>

            <div className="h-8 w-px bg-gray-700" />

            <div>
              <div className="text-xs text-gray-400">{t('simulation.decisions', 'Decisions')}</div>
              <div className="text-lg font-semibold text-gray-300">
                {decisionsMode}
              </div>
            </div>

            {hintsUsed > 0 && (
              <>
                <div className="h-8 w-px bg-gray-700" />
                <div>
                  <div className="text-xs text-gray-400">{t('simulation.hints', 'Hints')}</div>
                  <div className="text-lg font-semibold text-yellow-400">
                    {hintsUsed}
                  </div>
                </div>
              </>
            )}
          </div>

          {/* Center: Resources */}
          <div className="flex items-center gap-4 overflow-x-auto">
            {Object.entries(resources).map(([key, value]) => {
              const info = getResourceDisplay(key);
              return (
                <div
                  key={key}
                  className="flex items-center gap-2 bg-gray-800/50 px-3 py-2 rounded-lg flex-shrink-0"
                >
                  <span className="text-lg">{info.icon}</span>
                  <div>
                    <div className="text-xs text-gray-400">{info.label}</div>
                    <div className={`text-sm font-bold ${info.color}`}>
                      {formatValue(typeof value === 'number' ? value : 0, info.unit)}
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
              title={t('simulation.requestHint', 'Request a hint')}
            >
              <Lightbulb className="w-4 h-4" />
              <span className="text-sm font-medium">{t('simulation.hint', 'Hint')}</span>
            </button>

            <button
              onClick={onAbandon}
              className="flex items-center gap-2 px-4 py-2 bg-red-600 hover:bg-red-700 text-white rounded-lg transition"
              title={t('simulation.abandonSimulation', 'Abandon simulation')}
            >
              <X className="w-4 h-4" />
              <span className="text-sm font-medium">{t('simulation.quit', 'Quit')}</span>
            </button>
          </div>
        </div>
      </div>
    </div>
  );
};

export default withSimA11y(SimulationHUD, { toggle: false, closable: false });
