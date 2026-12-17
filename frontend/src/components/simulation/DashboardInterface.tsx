import { useState } from 'react';
import { withSimA11y } from './SimA11y';
import { motion } from 'framer-motion';
import { LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, Legend } from 'recharts';
import { TrendingUp, TrendingDown, Minus } from 'lucide-react';
import HintButton from './HintButton';
import { useTranslation } from 'react-i18next';

interface KPI {
  id: string;
  name: string;
  value: number;
  unit: string;
  good: number;
  previous?: number;
}

interface DashboardTask {
  id: number;
  title: string;
  description: string;
  input_type: 'allocation' | 'decision';
  options?: Array<{
    id: string;
    label: string;
    description: string;
  }>;
  constraints: {
    budget_limit?: number;
    [key: string]: any;
  };
  context: any;
}

interface DashboardInterfaceProps {
  sessionId: number;
  kpis: Record<string, number>;
  kpiDefinitions: KPI[];
  tasks: DashboardTask[];
  companyName: string;
  week: number;
  day: number;
  score: number;
  onSubmitTask: (taskId: number, response: any) => void;
}

function generateFallbackOptions(task: DashboardTask) {
  const desc = task.description.toLowerCase();
  if (desc.includes('channel') || desc.includes('advertis') || desc.includes('marketing')) {
    return [
      { id: 'social_media', label: 'Social Media', description: 'Social media advertising' },
      { id: 'search', label: 'Search/PPC', description: 'Paid search campaigns' },
      { id: 'content', label: 'Content Marketing', description: 'Content creation & distribution' },
      { id: 'email', label: 'Email Marketing', description: 'Email campaigns & automation' },
    ];
  }
  if (desc.includes('team') || desc.includes('staff') || desc.includes('hire')) {
    return [
      { id: 'engineering', label: 'Engineering', description: 'Development team' },
      { id: 'marketing', label: 'Marketing', description: 'Marketing team' },
      { id: 'sales', label: 'Sales', description: 'Sales team' },
      { id: 'operations', label: 'Operations', description: 'Operations & support' },
    ];
  }
  if (desc.includes('budget') || desc.includes('invest') || desc.includes('fund') || desc.includes('spend')) {
    return [
      { id: 'product_dev', label: 'Product Development', description: 'R&D and feature development' },
      { id: 'growth', label: 'Growth & Acquisition', description: 'User acquisition and marketing' },
      { id: 'infrastructure', label: 'Infrastructure', description: 'Systems and tooling' },
      { id: 'reserve', label: 'Cash Reserve', description: 'Keep as financial buffer' },
    ];
  }
  if (desc.includes('priorit') || desc.includes('focus') || desc.includes('strateg')) {
    return [
      { id: 'quality', label: 'Quality & Reliability', description: 'Focus on product quality' },
      { id: 'speed', label: 'Speed to Market', description: 'Ship faster, iterate quickly' },
      { id: 'customer', label: 'Customer Experience', description: 'Optimize user satisfaction' },
      { id: 'innovation', label: 'Innovation', description: 'Explore new opportunities' },
    ];
  }
  if (desc.includes('design') || desc.includes('ui') || desc.includes('ux') || desc.includes('layout')) {
    return [
      { id: 'minimal', label: 'Minimal & Clean', description: 'Simple, focused interface' },
      { id: 'feature_rich', label: 'Feature-Rich', description: 'Comprehensive with more options' },
      { id: 'data_driven', label: 'Data-Driven', description: 'Analytics and metrics focused' },
      { id: 'visual', label: 'Visual & Interactive', description: 'Rich visuals and animations' },
    ];
  }
  // Generic fallback — use task title words to create meaningful labels
  const titleWords = task.title?.split(/\s+/).filter((w: string) => w.length > 3) || [];
  const context = titleWords.slice(0, 2).join(' ') || 'Resource';
  return [
    { id: 'option_high', label: `High ${context}`, description: 'Aggressive approach — higher risk, higher reward' },
    { id: 'option_medium', label: `Balanced ${context}`, description: 'Moderate approach — balanced tradeoffs' },
    { id: 'option_low', label: `Conservative ${context}`, description: 'Safe approach — lower risk, steady progress' },
    { id: 'option_custom', label: `Custom ${context}`, description: 'Alternative approach — outside the box' },
  ];
}

export const DashboardInterface: React.FC<DashboardInterfaceProps> = ({
  sessionId,
  kpis,
  kpiDefinitions,
  tasks,
  companyName,
  week,
  day,
  score,
  onSubmitTask
}) => {
  const { t, i18n } = useTranslation();
  const language = i18n.language;
  const [activeTask, setActiveTask] = useState<DashboardTask | null>(
    tasks.length > 0 ? tasks[0] : null
  );
  const [allocations, setAllocations] = useState<Record<string, number>>({});
  const [selectedOption, setSelectedOption] = useState<string>('');

  // Helper to get localized text
  const getLocalizedText = (obj: any, field: string) => {
    if (language === 'ar' && obj[`${field}_ar`]) {
      return obj[`${field}_ar`];
    }
    return obj[field] || '';
  };

  // Prepare KPI data with trends
  const kpiData = kpiDefinitions.map(def => {
    const current = kpis[def.id] || 0;
    const previous = def.previous || def.good;
    const change = current - previous;
    const changePercent = previous !== 0 ? (change / previous) * 100 : 0;

    return {
      ...def,
      value: current,
      change,
      changePercent,
      status: current >= def.good ? 'good' : current >= def.good * 0.8 ? 'warning' : 'critical'
    };
  });

  const handleSubmitAllocation = () => {
    if (!activeTask) return;

    const totalAllocated = Object.values(allocations).reduce((sum, val) => sum + val, 0);
    const budget = activeTask.constraints.budget_limit || 100;

    if (totalAllocated === 0) {
      alert('Please allocate at least some budget before submitting.');
      return;
    }

    if (totalAllocated > budget) {
      alert(`Total allocation ($${totalAllocated.toLocaleString()}) exceeds budget ($${budget.toLocaleString()})`);
      return;
    }

    onSubmitTask(activeTask.id, {
      type: 'allocation',
      allocations,
      total: totalAllocated
    });

    setAllocations({});
    setActiveTask(tasks.find(t => t.id !== activeTask.id) || null);
  };

  const handleSubmitDecision = () => {
    if (!activeTask || !selectedOption) return;

    onSubmitTask(activeTask.id, {
      type: 'decision',
      selected_option: selectedOption
    });

    setSelectedOption('');
    setActiveTask(tasks.find(t => t.id !== activeTask.id) || null);
  };

  const KPITrend = ({ change }: { change: number }) => {
    if (change > 0) return <TrendingUp className="w-4 h-4 text-green-500" />;
    if (change < 0) return <TrendingDown className="w-4 h-4 text-red-500" />;
    return <Minus className="w-4 h-4 text-gray-500" />;
  };

  return (
    <div className="min-h-screen bg-gradient-to-br from-gray-900 via-blue-900 to-gray-900 text-white p-6">

      {/* Header */}
      <div className="mb-6 flex justify-between items-center">
        <div>
          <h1 className="text-3xl font-bold">{companyName}</h1>
          <p className="text-gray-400">{t('simPlayer.week')} {week}, {t('simPlayer.day')} {day}</p>
        </div>
        <div className="text-end">
          <div className="text-sm text-gray-400">{t('simPlayer.score')}</div>
          <div className="text-3xl font-bold text-blue-400">{score}</div>
        </div>
      </div>

      {/* KPI Cards */}
      <div className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-6 gap-4 mb-6">
        {kpiData.map((kpi) => (
          <motion.div
            key={kpi.id}
            initial={{ scale: 0.95, opacity: 0 }}
            animate={{ scale: 1, opacity: 1 }}
            className={`p-4 rounded-xl border-2 ${
              kpi.status === 'good'
                ? 'bg-green-900/20 border-green-500/30'
                : kpi.status === 'warning'
                ? 'bg-yellow-900/20 border-yellow-500/30'
                : 'bg-red-900/20 border-red-500/30'
            }`}
          >
            <div className="text-xs text-gray-400 mb-1">{kpi.name}</div>
            <div className="flex items-center gap-2">
              <div className="text-2xl font-bold">
                {kpi.value.toFixed(1)}
                {kpi.unit}
              </div>
              <KPITrend change={kpi.change} />
            </div>
            {kpi.changePercent !== 0 && (
              <div className={`text-xs ${kpi.change > 0 ? 'text-green-400' : 'text-red-400'}`}>
                {kpi.change > 0 ? '+' : ''}
                {kpi.changePercent.toFixed(1)}%
              </div>
            )}
          </motion.div>
        ))}
      </div>

      {/* Main Content: Chart + Task */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* KPI Trend Chart */}
        <div className="bg-gray-800/50 rounded-xl p-6 border border-gray-700">
          <h2 className="text-xl font-bold mb-4">KPI Trends</h2>
          <ResponsiveContainer width="100%" height={300}>
            <LineChart
              data={[
                { week: week - 2, ...Object.fromEntries(kpiData.map(k => [k.id, k.previous || k.good])) },
                { week: week - 1, ...Object.fromEntries(kpiData.map(k => [k.id, k.previous || k.good])) },
                { week, ...kpis }
              ]}
            >
              <CartesianGrid strokeDasharray="3 3" stroke="#374151" />
              <XAxis dataKey="week" stroke="#9CA3AF" />
              <YAxis stroke="#9CA3AF" />
              <Tooltip
                contentStyle={{ backgroundColor: '#1F2937', border: '1px solid #374151' }}
              />
              <Legend />
              {kpiData.slice(0, 3).map((kpi, idx) => (
                <Line
                  key={kpi.id}
                  type="monotone"
                  dataKey={kpi.id}
                  stroke={['#3B82F6', '#10B981', '#F59E0B'][idx]}
                  strokeWidth={2}
                  name={kpi.name}
                />
              ))}
            </LineChart>
          </ResponsiveContainer>
        </div>

        {/* Active Task */}
        <div className="bg-gray-800/50 rounded-xl p-6 border border-gray-700">
          {activeTask ? (
            <>
              <h2 className="text-xl font-bold mb-2">{getLocalizedText(activeTask, 'title')}</h2>
              <p className="text-gray-400 mb-6">{getLocalizedText(activeTask, 'description')}</p>

              {activeTask.input_type === 'allocation' && (
                <div className="space-y-4">
                  <div className="flex justify-between items-center">
                    <span className="text-sm text-gray-400">{t('simPlayer.budgetAvailable')}</span>
                    <span className="text-lg font-bold text-blue-400">
                      ${(activeTask.constraints.budget_limit || 100000).toLocaleString()}
                    </span>
                  </div>

                  <div className="space-y-3">
                    {(activeTask.options && activeTask.options.length > 0
                      ? activeTask.options
                      : generateFallbackOptions(activeTask)
                    ).map((option) => (
                      <div key={option.id} className="space-y-2">
                        <label className="text-sm font-medium">{getLocalizedText(option, 'label')}</label>
                        <input
                          type="range"
                          min="0"
                          max={activeTask.constraints.budget_limit}
                          step="1000"
                          value={allocations[option.id] || 0}
                          onChange={(e) =>
                            setAllocations({ ...allocations, [option.id]: parseInt(e.target.value) })
                          }
                          className="w-full"
                        />
                        <div className="flex justify-between text-sm">
                          <input
                            type="number"
                            value={allocations[option.id] || 0}
                            onChange={(e) =>
                              setAllocations({ ...allocations, [option.id]: parseInt(e.target.value) || 0 })
                            }
                            className="w-24 px-2 py-1 bg-gray-700 rounded"
                          />
                          <span className="text-gray-400">
                            {((allocations[option.id] || 0) / activeTask.constraints.budget_limit * 100).toFixed(0)}%
                          </span>
                        </div>
                      </div>
                    ))}
                  </div>

                  <div className="pt-4 border-t border-gray-700">
                    <div className="flex justify-between mb-4">
                      <span>{t('simPlayer.totalAllocated')}</span>
                      <span className="font-bold">
                        ${Object.values(allocations).reduce((sum, val) => sum + val, 0).toLocaleString()}
                      </span>
                    </div>
                    <div className="flex gap-3">
                      <HintButton sessionId={sessionId} taskId={activeTask.id} />
                      <button
                        onClick={handleSubmitAllocation}
                        className="flex-1 px-6 py-3 bg-blue-600 hover:bg-blue-700 rounded-lg font-semibold transition"
                      >
                        {t('simPlayer.submitAllocation')}
                      </button>
                    </div>
                  </div>
                </div>
              )}

              {activeTask.input_type === 'decision' && (
                <div className="space-y-4">
                  {activeTask.options?.map((option) => (
                    <button
                      key={option.id}
                      onClick={() => setSelectedOption(option.id)}
                      className={`w-full text-start p-4 rounded-lg border-2 transition ${
                        selectedOption === option.id
                          ? 'bg-blue-600 border-blue-500'
                          : 'bg-gray-700 border-gray-600 hover:border-gray-500'
                      }`}
                    >
                      <div className="font-semibold mb-1">{getLocalizedText(option, 'label')}</div>
                      <div className="text-sm text-gray-400">{getLocalizedText(option, 'description')}</div>
                    </button>
                  ))}

                  <div className="flex gap-3">
                    <HintButton sessionId={sessionId} taskId={activeTask.id} />
                    <button
                      onClick={handleSubmitDecision}
                      disabled={!selectedOption}
                      className="flex-1 px-6 py-3 bg-blue-600 hover:bg-blue-700 disabled:bg-gray-600 disabled:cursor-not-allowed rounded-lg font-semibold transition"
                    >
                      {t('simPlayer.submitDecision')}
                    </button>
                  </div>
                </div>
              )}
            </>
          ) : (
            <div className="text-center py-12">
              <div className="text-6xl mb-4">✅</div>
              <div className="text-xl font-bold mb-2">All Tasks Complete</div>
              <div className="text-gray-400">Ready to advance to next period</div>
            </div>
          )}
        </div>
      </div>

      {/* Task Queue */}
      {tasks.length > 1 && (
        <div className="mt-6 p-4 bg-gray-800/30 rounded-xl border border-gray-700">
          <h3 className="text-sm font-semibold text-gray-400 mb-2">Pending Tasks</h3>
          <div className="flex gap-2 overflow-x-auto">
            {tasks.slice(1).map((task) => (
              <div
                key={task.id}
                className="px-4 py-2 bg-gray-700 rounded-lg text-sm whitespace-nowrap"
              >
                {task.title}
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
};

export default withSimA11y(DashboardInterface);
