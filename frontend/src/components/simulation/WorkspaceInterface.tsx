import { useState } from 'react';
import { motion } from 'framer-motion';
import { FileText, Save, Lightbulb, CheckCircle } from 'lucide-react';
import { useLanguage } from '../../contexts/LanguageContext';
import LanguageToggle from '../LanguageToggle';
import HintButton from './HintButton';

interface WorkspaceTask {
  id: number;
  title: string;
  title_ar?: string;
  description: string;
  description_ar?: string;
  input_type: 'creation';
  constraints: {
    format?: string;
    min_length?: number;
    max_length?: number;
    required_sections?: string[];
    examples?: string[];
  };
  context: any;
}

interface WorkspaceInterfaceProps {
  sessionId: number;
  tasks: WorkspaceTask[];
  onSubmitTask: (taskId: number, response: any) => void;
}

export const WorkspaceInterface: React.FC<WorkspaceInterfaceProps> = ({
  sessionId,
  tasks,
  onSubmitTask
}) => {
  const { language, t } = useLanguage();
  const [activeTask, setActiveTask] = useState<WorkspaceTask | null>(
    tasks.length > 0 ? tasks[0] : null
  );
  const [content, setContent] = useState<Record<string, string>>({});
  const [activeSectionTab, setActiveSectionTab] = useState<string>('');

  // Helper to get localized text
  const getLocalizedText = (obj: any, field: string) => {
    if (language === 'ar' && obj[`${field}_ar`]) {
      return obj[`${field}_ar`];
    }
    return obj[field] || '';
  };

  const handleSubmit = () => {
    if (!activeTask) return;

    const minLength = activeTask.constraints.min_length || 50;
    const requiredSections = activeTask.constraints.required_sections || [];

    // Check required sections
    if (requiredSections.length > 0) {
      const missingSections = requiredSections.filter(
        section => !content[section]?.trim()
      );
      if (missingSections.length > 0) {
        alert(`Missing required sections: ${missingSections.join(', ')}`);
        return;
      }
    }

    // Check min length
    const totalLength = Object.values(content).join('').length;
    if (totalLength < minLength) {
      alert(`Content too short (${totalLength}/${minLength} characters minimum)`);
      return;
    }

    onSubmitTask(activeTask.id, {
      type: 'creation',
      content: requiredSections.length > 0 ? content : { main: content['main'] || '' },
      format: activeTask.constraints.format
    });

    setContent({});
    setActiveTask(tasks.find(t => t.id !== activeTask.id) || null);
    setActiveSectionTab('');
  };

  const requiredSections = activeTask?.constraints.required_sections || [];
  const hasSections = requiredSections.length > 0;

  // Auto-select first section tab
  if (hasSections && !activeSectionTab && requiredSections.length > 0) {
    setActiveSectionTab(requiredSections[0]);
  }

  const getTotalCharacters = () => {
    return Object.values(content).reduce((sum, text) => sum + text.length, 0);
  };

  const getCompletedSections = () => {
    return requiredSections.filter(section => content[section]?.trim()).length;
  };

  return (
    <div className="min-h-screen bg-gradient-to-br from-indigo-900 via-slate-900 to-indigo-900 text-white p-6">
      <div className="max-w-6xl mx-auto">
        {/* Language Toggle */}
        <div className="flex justify-end mb-4">
          <LanguageToggle />
        </div>

        <h1 className="text-3xl font-bold mb-6 flex items-center gap-3">
          <FileText className="w-8 h-8" />
          {t('workspace.title')}
        </h1>

        {activeTask ? (
          <div className="space-y-6">
            {/* Task Header */}
            <div className="bg-gray-800/50 rounded-xl p-6 border border-gray-700">
              <h2 className="text-2xl font-bold mb-3">{getLocalizedText(activeTask, 'title')}</h2>
              <p className="text-gray-400 mb-4">{getLocalizedText(activeTask, 'description')}</p>

              {activeTask.constraints.format && (
                <div className="inline-flex items-center gap-2 px-3 py-1 bg-indigo-900/50 rounded-full text-sm">
                  <FileText className="w-4 h-4" />
                  Format: {activeTask.constraints.format}
                </div>
              )}
            </div>

            {/* Examples (if provided) */}
            {activeTask.constraints.examples && activeTask.constraints.examples.length > 0 && (
              <div className="bg-blue-900/20 rounded-xl p-6 border-2 border-blue-500/30">
                <div className="flex items-center gap-2 mb-3">
                  <Lightbulb className="w-5 h-5 text-blue-400" />
                  <h3 className="font-semibold text-blue-200">Examples & Guidance</h3>
                </div>
                <div className="space-y-2">
                  {activeTask.constraints.examples.map((example, idx) => (
                    <div key={idx} className="text-sm text-blue-100 pl-4 border-l-2 border-blue-500/50">
                      {example}
                    </div>
                  ))}
                </div>
              </div>
            )}

            {/* Progress Indicator */}
            {hasSections && (
              <div className="bg-gray-800/50 rounded-xl p-4 border border-gray-700">
                <div className="flex items-center justify-between mb-2">
                  <span className="text-sm text-gray-400">Progress</span>
                  <span className="text-sm font-semibold">
                    {getCompletedSections()} / {requiredSections.length} sections
                  </span>
                </div>
                <div className="w-full bg-gray-700 rounded-full h-2">
                  <motion.div
                    initial={{ width: 0 }}
                    animate={{
                      width: `${(getCompletedSections() / requiredSections.length) * 100}%`
                    }}
                    className="bg-indigo-600 h-2 rounded-full"
                  />
                </div>
              </div>
            )}

            {/* Section Tabs (if required_sections provided) */}
            {hasSections && (
              <div className="bg-gray-800/50 rounded-t-xl border border-gray-700 border-b-0">
                <div className="flex overflow-x-auto">
                  {requiredSections.map((section) => (
                    <button
                      key={section}
                      onClick={() => setActiveSectionTab(section)}
                      className={`px-6 py-3 font-semibold border-b-2 transition whitespace-nowrap ${
                        activeSectionTab === section
                          ? 'border-indigo-500 text-indigo-400'
                          : 'border-transparent text-gray-400 hover:text-gray-300'
                      }`}
                    >
                      <div className="flex items-center gap-2">
                        {content[section]?.trim() && (
                          <CheckCircle className="w-4 h-4 text-green-500" />
                        )}
                        {section}
                      </div>
                    </button>
                  ))}
                </div>
              </div>
            )}

            {/* Content Editor */}
            <div className="bg-gray-800/50 rounded-xl p-6 border border-gray-700">
              {hasSections && activeSectionTab && (
                <h3 className="text-lg font-semibold mb-3 text-indigo-300">
                  {activeSectionTab}
                </h3>
              )}

              <textarea
                value={hasSections ? (content[activeSectionTab] || '') : (content['main'] || '')}
                onChange={(e) =>
                  setContent({
                    ...content,
                    [hasSections ? activeSectionTab : 'main']: e.target.value
                  })
                }
                placeholder={
                  hasSections
                    ? `Write your ${activeSectionTab.toLowerCase()} here...`
                    : 'Start writing your content...'
                }
                className="w-full h-96 px-4 py-3 bg-gray-900 text-white rounded-lg border border-gray-600 focus:border-indigo-500 focus:outline-none resize-none font-mono text-sm"
                maxLength={activeTask.constraints.max_length}
              />

              <div className="flex justify-between items-center mt-4">
                <div className="text-sm text-gray-400">
                  {getTotalCharacters()}
                  <span> / {activeTask.constraints.min_length || 50} min</span>
                  {activeTask.constraints.max_length && (
                    <span> (max: {activeTask.constraints.max_length})</span>
                  )}
                  {' characters'}
                </div>
                <div className="flex gap-3">
                  <HintButton sessionId={sessionId} taskId={activeTask.id} />
                  <button
                    onClick={handleSubmit}
                    disabled={
                      getTotalCharacters() < (activeTask.constraints.min_length || 50) ||
                      (hasSections && getCompletedSections() < requiredSections.length)
                    }
                    className="px-6 py-3 bg-indigo-600 hover:bg-indigo-700 disabled:bg-gray-600 disabled:cursor-not-allowed rounded-lg font-semibold transition flex items-center gap-2"
                  >
                    <Save className="w-4 h-4" />
                    Submit Work
                  </button>
                </div>
              </div>
            </div>

            {/* Requirements Checklist */}
            <div className="bg-gray-800/50 rounded-xl p-6 border border-gray-700">
              <h3 className="text-sm font-semibold text-gray-400 mb-3">Requirements:</h3>
              <div className="space-y-2">
                {activeTask.constraints.min_length && (
                  <div className="flex items-center gap-2">
                    <CheckCircle
                      className={`w-4 h-4 ${
                        getTotalCharacters() >= activeTask.constraints.min_length
                          ? 'text-green-500'
                          : 'text-gray-600'
                      }`}
                    />
                    <span className="text-sm">
                      Minimum {activeTask.constraints.min_length} characters
                    </span>
                  </div>
                )}
                {hasSections && requiredSections.map((section) => (
                  <div key={section} className="flex items-center gap-2">
                    <CheckCircle
                      className={`w-4 h-4 ${
                        content[section]?.trim() ? 'text-green-500' : 'text-gray-600'
                      }`}
                    />
                    <span className="text-sm">Complete "{section}" section</span>
                  </div>
                ))}
              </div>
            </div>
          </div>
        ) : (
          <div className="bg-gray-800/50 rounded-xl p-12 border border-gray-700 text-center">
            <div className="text-6xl mb-4">✅</div>
            <div className="text-xl font-bold mb-2">All Work Submitted</div>
            <div className="text-gray-400">No pending creation tasks</div>
          </div>
        )}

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
                  📝 {task.title}
                </div>
              ))}
            </div>
          </div>
        )}
      </div>
    </div>
  );
};

export default WorkspaceInterface;
