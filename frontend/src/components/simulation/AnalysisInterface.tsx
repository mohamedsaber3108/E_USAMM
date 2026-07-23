import { useState } from 'react';
import { BarChart, Bar, LineChart, Line, PieChart, Pie, Cell, XAxis, YAxis, CartesianGrid, Tooltip, Legend, ResponsiveContainer } from 'recharts';
import { TrendingUp, AlertTriangle, CheckCircle2, FileSpreadsheet } from 'lucide-react';
import { useLanguage } from '../../contexts/LanguageContext';
import LanguageToggle from '../LanguageToggle';
import HintButton from './HintButton';

interface AnalysisTask {
  id: number;
  title: string;
  title_ar?: string;
  description: string;
  description_ar?: string;
  input_type: 'analysis';
  options?: Array<{
    id: string;
    label: string;
    description: string;
  }>;
  constraints: {
    data_source: any;
    chart_type?: 'bar' | 'line' | 'pie' | 'table';
    questions?: string[];
  };
  context: any;
}

interface AnalysisInterfaceProps {
  sessionId: number;
  tasks: AnalysisTask[];
  onSubmitTask: (taskId: number, response: any) => void;
}

const COLORS = ['#3B82F6', '#10B981', '#F59E0B', '#EF4444', '#8B5CF6', '#EC4899'];

export const AnalysisInterface: React.FC<AnalysisInterfaceProps> = ({
  sessionId,
  tasks,
  onSubmitTask
}) => {
  const { language } = useLanguage();
  const [activeTask, setActiveTask] = useState<AnalysisTask | null>(
    tasks.length > 0 ? tasks[0] : null
  );
  const [answers, setAnswers] = useState<Record<string, string>>({});
  const [selectedOption, setSelectedOption] = useState<string>('');

  const getLocalizedText = (obj: any, field: string) => {
    if (language === 'ar' && obj[`${field}_ar`]) {
      return obj[`${field}_ar`];
    }
    return obj[field] || '';
  };

  const handleSubmit = () => {
    if (!activeTask) return;

    const hasQuestions = activeTask.constraints.questions && activeTask.constraints.questions.length > 0;
    const hasOptions = activeTask.options && activeTask.options.length > 0;

    if (hasQuestions) {
      const unanswered = activeTask.constraints.questions?.filter(
        q => !answers[q]?.trim()
      ) || [];
      if (unanswered.length > 0) {
        alert('Please answer all questions');
        return;
      }

      onSubmitTask(activeTask.id, {
        type: 'analysis',
        answers
      });
    } else if (hasOptions) {
      if (!selectedOption) {
        alert('Please select an option');
        return;
      }

      onSubmitTask(activeTask.id, {
        type: 'analysis',
        selected_option: selectedOption
      });
    }

    setAnswers({});
    setSelectedOption('');
    setActiveTask(tasks.find(t => t.id !== activeTask.id) || null);
  };

  const renderChart = (task: AnalysisTask) => {
    const data = task.constraints.data_source;
    const chartType = task.constraints.chart_type || 'bar';

    if (!data || !Array.isArray(data)) return null;

    switch (chartType) {
      case 'line':
        return (
          <ResponsiveContainer width="100%" height={300}>
            <LineChart data={data}>
              <CartesianGrid strokeDasharray="3 3" stroke="#374151" />
              <XAxis dataKey="name" stroke="#9CA3AF" />
              <YAxis stroke="#9CA3AF" />
              <Tooltip contentStyle={{ backgroundColor: '#1F2937', border: '1px solid #374151' }} />
              <Legend />
              {Object.keys(data[0] || {})
                .filter(key => key !== 'name')
                .map((key, idx) => (
                  <Line
                    key={key}
                    type="monotone"
                    dataKey={key}
                    stroke={COLORS[idx % COLORS.length]}
                    strokeWidth={2}
                  />
                ))}
            </LineChart>
          </ResponsiveContainer>
        );

      case 'pie':
        return (
          <ResponsiveContainer width="100%" height={300}>
            <PieChart>
              <Pie
                data={data}
                cx="50%"
                cy="50%"
                labelLine={false}
                label={({ name, percent }) => `${name}: ${(percent * 100).toFixed(0)}%`}
                outerRadius={100}
                fill="#8884d8"
                dataKey="value"
              >
                {data.map((entry, index) => (
                  <Cell key={`cell-${index}`} fill={COLORS[index % COLORS.length]} />
                ))}
              </Pie>
              <Tooltip contentStyle={{ backgroundColor: '#1F2937', border: '1px solid #374151' }} />
            </PieChart>
          </ResponsiveContainer>
        );

      case 'table':
        const headers = Object.keys(data[0] || {});
        return (
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead>
                <tr className="border-b border-gray-700">
                  {headers.map(header => (
                    <th key={header} className="px-4 py-3 text-left font-semibold text-gray-300">
                      {header}
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {data.map((row, idx) => (
                  <tr key={idx} className="border-b border-gray-800 hover:bg-gray-800/30">
                    {headers.map(header => (
                      <td key={header} className="px-4 py-3 text-gray-400">
                        {typeof row[header] === 'number' ? row[header].toLocaleString() : row[header]}
                      </td>
                    ))}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        );

      case 'bar':
      default:
        return (
          <ResponsiveContainer width="100%" height={300}>
            <BarChart data={data}>
              <CartesianGrid strokeDasharray="3 3" stroke="#374151" />
              <XAxis dataKey="name" stroke="#9CA3AF" />
              <YAxis stroke="#9CA3AF" />
              <Tooltip contentStyle={{ backgroundColor: '#1F2937', border: '1px solid #374151' }} />
              <Legend />
              {Object.keys(data[0] || {})
                .filter(key => key !== 'name')
                .map((key, idx) => (
                  <Bar key={key} dataKey={key} fill={COLORS[idx % COLORS.length]} />
                ))}
            </BarChart>
          </ResponsiveContainer>
        );
    }
  };

  return (
    <div className="min-h-screen bg-gradient-to-br from-emerald-900 via-slate-900 to-emerald-900 text-white p-6">
      <div className="max-w-6xl mx-auto">
        <div className="flex justify-end mb-4">
          <LanguageToggle />
        </div>
        <h1 className="text-3xl font-bold mb-6 flex items-center gap-3">
          <FileSpreadsheet className="w-8 h-8" />
          Data Analysis
        </h1>

        {activeTask ? (
          <div className="space-y-6">
            {/* Task Header */}
            <div className="bg-gray-800/50 rounded-xl p-6 border border-gray-700">
              <h2 className="text-2xl font-bold mb-3">{getLocalizedText(activeTask, 'title')}</h2>
              <p className="text-gray-400">{getLocalizedText(activeTask, 'description')}</p>
            </div>

            {/* Data Visualization */}
            {activeTask.constraints.data_source && (
              <div className="bg-gray-800/50 rounded-xl p-6 border border-gray-700">
                <h3 className="text-lg font-semibold mb-4 flex items-center gap-2">
                  <TrendingUp className="w-5 h-5 text-emerald-400" />
                  Data Visualization
                </h3>
                {renderChart(activeTask)}
              </div>
            )}

            {/* Analysis Questions */}
            {activeTask.constraints.questions && activeTask.constraints.questions.length > 0 && (
              <div className="bg-gray-800/50 rounded-xl p-6 border border-gray-700">
                <h3 className="text-lg font-semibold mb-4 flex items-center gap-2">
                  <AlertTriangle className="w-5 h-5 text-yellow-400" />
                  Analysis Questions
                </h3>
                <div className="space-y-6">
                  {activeTask.constraints.questions.map((question, idx) => (
                    <div key={idx} className="space-y-2">
                      <label className="block font-medium">
                        {idx + 1}. {question}
                      </label>
                      <textarea
                        value={answers[question] || ''}
                        onChange={(e) => setAnswers({ ...answers, [question]: e.target.value })}
                        placeholder="Enter your analysis..."
                        className="w-full h-24 px-4 py-3 bg-gray-900 text-white rounded-lg border border-gray-600 focus:border-emerald-500 focus:outline-none resize-none"
                      />
                    </div>
                  ))}
                </div>
              </div>
            )}

            {/* Multiple Choice Options */}
            {activeTask.options && activeTask.options.length > 0 && (
              <div className="bg-gray-800/50 rounded-xl p-6 border border-gray-700">
                <h3 className="text-lg font-semibold mb-4">Select Your Conclusion:</h3>
                <div className="space-y-3">
                  {activeTask.options.map((option) => (
                    <button
                      key={option.id}
                      onClick={() => setSelectedOption(option.id)}
                      className={`w-full text-left p-4 rounded-lg border-2 transition ${
                        selectedOption === option.id
                          ? 'bg-emerald-600 border-emerald-500'
                          : 'bg-gray-700 border-gray-600 hover:border-gray-500'
                      }`}
                    >
                      <div className="font-semibold mb-1">{option.label}</div>
                      <div className="text-sm text-gray-400">{option.description}</div>
                    </button>
                  ))}
                </div>
              </div>
            )}

            {/* Submit Button */}
            <div className="flex justify-end gap-3">
              <HintButton sessionId={sessionId} taskId={activeTask.id} />
              <button
                onClick={handleSubmit}
                disabled={
                  (activeTask.constraints.questions &&
                    activeTask.constraints.questions.some(q => !answers[q]?.trim())) ||
                  (activeTask.options && !selectedOption)
                }
                className="px-8 py-4 bg-emerald-600 hover:bg-emerald-700 disabled:bg-gray-600 disabled:cursor-not-allowed rounded-lg font-semibold text-lg transition flex items-center gap-2"
              >
                <CheckCircle2 className="w-5 h-5" />
                Submit Analysis
              </button>
            </div>
          </div>
        ) : (
          <div className="bg-gray-800/50 rounded-xl p-12 border border-gray-700 text-center">
            <div className="text-6xl mb-4">✅</div>
            <div className="text-xl font-bold mb-2">All Analysis Complete</div>
            <div className="text-gray-400">No pending analysis tasks</div>
          </div>
        )}

        {/* Task Queue */}
        {tasks.length > 1 && (
          <div className="mt-6 p-4 bg-gray-800/30 rounded-xl border border-gray-700">
            <h3 className="text-sm font-semibold text-gray-400 mb-2">Pending Analysis</h3>
            <div className="flex gap-2 overflow-x-auto">
              {tasks.slice(1).map((task) => (
                <div
                  key={task.id}
                  className="px-4 py-2 bg-gray-700 rounded-lg text-sm whitespace-nowrap"
                >
                  📊 {task.title}
                </div>
              ))}
            </div>
          </div>
        )}
      </div>
    </div>
  );
};

export default AnalysisInterface;
