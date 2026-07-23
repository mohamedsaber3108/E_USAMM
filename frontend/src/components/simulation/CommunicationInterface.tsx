import { useState } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import { Send, User, Building, Clock, Mail } from 'lucide-react';
import { useLanguage } from '../../contexts/LanguageContext';
import LanguageToggle from '../LanguageToggle';
import HintButton from './HintButton';

interface Stakeholder {
  id: string;
  name: string;
  role: string;
  mood: 'happy' | 'neutral' | 'concerned' | 'angry';
  context?: string;
}

interface CommunicationTask {
  id: number;
  title: string;
  title_ar?: string;
  description: string;
  description_ar?: string;
  input_type: 'communication';
  constraints: {
    recipient: string;
    tone?: string[];
    max_length?: number;
    required_points?: string[];
  };
  context: {
    situation: string;
    stakeholder: Stakeholder;
    previous_messages?: Array<{
      from: string;
      content: string;
      timestamp: string;
    }>;
  };
}

interface CommunicationInterfaceProps {
  sessionId: number;
  tasks: CommunicationTask[];
  stakeholders: Stakeholder[];
  onSubmitTask: (taskId: number, response: any) => void;
}

const MOOD_COLORS = {
  happy: 'border-green-500 bg-green-900/20',
  neutral: 'border-blue-500 bg-blue-900/20',
  concerned: 'border-yellow-500 bg-yellow-900/20',
  angry: 'border-red-500 bg-red-900/20'
};

const MOOD_EMOJIS = {
  happy: '😊',
  neutral: '😐',
  concerned: '😟',
  angry: '😠'
};

export const CommunicationInterface: React.FC<CommunicationInterfaceProps> = ({
  sessionId,
  tasks,
  stakeholders,
  onSubmitTask
}) => {
  const { language } = useLanguage();
  const [activeTask, setActiveTask] = useState<CommunicationTask | null>(
    tasks.length > 0 ? tasks[0] : null
  );
  const [message, setMessage] = useState('');
  const [selectedTone, setSelectedTone] = useState<string>('');

  const getLocalizedText = (obj: any, field: string) => {
    if (language === 'ar' && obj[`${field}_ar`]) {
      return obj[`${field}_ar`];
    }
    return obj[field] || '';
  };

  const handleSubmit = () => {
    if (!activeTask || !message.trim()) return;

    const maxLength = activeTask.constraints.max_length || 500;
    if (message.length > maxLength) {
      alert(`Message too long (${message.length}/${maxLength} characters)`);
      return;
    }

    onSubmitTask(activeTask.id, {
      type: 'communication',
      message: message.trim(),
      tone: selectedTone,
      recipient: activeTask.constraints.recipient
    });

    setMessage('');
    setSelectedTone('');
    setActiveTask(tasks.find(t => t.id !== activeTask.id) || null);
  };

  const currentStakeholder = activeTask?.context.stakeholder;
  const previousMessages = activeTask?.context.previous_messages || [];

  return (
    <div className="min-h-screen bg-gradient-to-br from-slate-900 via-purple-900 to-slate-900 text-white p-6">
      <div className="max-w-7xl mx-auto">
        <div className="flex justify-end mb-4">
          <LanguageToggle />
        </div>
        <h1 className="text-3xl font-bold mb-6">Communication Center</h1>

        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
          {/* Stakeholder List */}
          <div className="bg-gray-800/50 rounded-xl p-6 border border-gray-700">
            <h2 className="text-xl font-bold mb-4 flex items-center gap-2">
              <Building className="w-5 h-5" />
              Stakeholders
            </h2>
            <div className="space-y-3">
              {stakeholders.map((stakeholder) => (
                <div
                  key={stakeholder.id}
                  className={`p-4 rounded-lg border-2 ${MOOD_COLORS[stakeholder.mood]}`}
                >
                  <div className="flex items-start gap-3">
                    <div className="text-3xl">{MOOD_EMOJIS[stakeholder.mood]}</div>
                    <div className="flex-1">
                      <div className="font-semibold">{stakeholder.name}</div>
                      <div className="text-sm text-gray-400">{stakeholder.role}</div>
                      {stakeholder.context && (
                        <div className="text-xs text-gray-500 mt-1">{stakeholder.context}</div>
                      )}
                    </div>
                  </div>
                </div>
              ))}
            </div>
          </div>

          {/* Communication Interface */}
          <div className="lg:col-span-2 space-y-6">
            {activeTask ? (
              <>
                {/* Task Header */}
                <div className="bg-gray-800/50 rounded-xl p-6 border border-gray-700">
                  <div className="flex items-start gap-4">
                    <Mail className="w-6 h-6 text-blue-400 mt-1" />
                    <div className="flex-1">
                      <h2 className="text-xl font-bold mb-2">{getLocalizedText(activeTask, 'title')}</h2>
                      <p className="text-gray-400 mb-4">{getLocalizedText(activeTask, 'description')}</p>

                      {currentStakeholder && (
                        <div className="flex items-center gap-3 p-3 bg-gray-700/50 rounded-lg">
                          <div className="text-2xl">{MOOD_EMOJIS[currentStakeholder.mood]}</div>
                          <div>
                            <div className="font-semibold">To: {currentStakeholder.name}</div>
                            <div className="text-sm text-gray-400">{currentStakeholder.role}</div>
                          </div>
                        </div>
                      )}
                    </div>
                  </div>
                </div>

                {/* Previous Messages */}
                {previousMessages.length > 0 && (
                  <div className="bg-gray-800/50 rounded-xl p-6 border border-gray-700">
                    <h3 className="text-sm font-semibold text-gray-400 mb-4 flex items-center gap-2">
                      <Clock className="w-4 h-4" />
                      Previous Messages
                    </h3>
                    <div className="space-y-3 max-h-64 overflow-y-auto">
                      {previousMessages.map((msg, idx) => (
                        <div
                          key={idx}
                          className={`p-3 rounded-lg ${
                            msg.from === 'You'
                              ? 'bg-blue-900/30 ml-8'
                              : 'bg-gray-700/30 mr-8'
                          }`}
                        >
                          <div className="flex items-center gap-2 mb-1">
                            <User className="w-3 h-3" />
                            <span className="text-xs font-semibold">{msg.from}</span>
                            <span className="text-xs text-gray-500">{msg.timestamp}</span>
                          </div>
                          <p className="text-sm">{msg.content}</p>
                        </div>
                      ))}
                    </div>
                  </div>
                )}

                {/* Situation Context */}
                {activeTask.context.situation && (
                  <div className="bg-amber-900/20 rounded-xl p-4 border-2 border-amber-500/30">
                    <div className="font-semibold text-amber-200 mb-2">Situation:</div>
                    <p className="text-amber-100 text-sm">{activeTask.context.situation}</p>
                  </div>
                )}

                {/* Tone Selection */}
                {activeTask.constraints.tone && activeTask.constraints.tone.length > 0 && (
                  <div className="bg-gray-800/50 rounded-xl p-6 border border-gray-700">
                    <h3 className="text-sm font-semibold text-gray-400 mb-3">Select Tone:</h3>
                    <div className="flex flex-wrap gap-2">
                      {activeTask.constraints.tone.map((tone) => (
                        <button
                          key={tone}
                          onClick={() => setSelectedTone(tone)}
                          className={`px-4 py-2 rounded-lg border-2 transition ${
                            selectedTone === tone
                              ? 'bg-purple-600 border-purple-500'
                              : 'bg-gray-700 border-gray-600 hover:border-gray-500'
                          }`}
                        >
                          {tone}
                        </button>
                      ))}
                    </div>
                  </div>
                )}

                {/* Required Points */}
                {activeTask.constraints.required_points && activeTask.constraints.required_points.length > 0 && (
                  <div className="bg-gray-800/50 rounded-xl p-6 border border-gray-700">
                    <h3 className="text-sm font-semibold text-gray-400 mb-3">Must Address:</h3>
                    <ul className="list-disc list-inside space-y-1 text-sm">
                      {activeTask.constraints.required_points.map((point, idx) => (
                        <li key={idx} className="text-gray-300">{point}</li>
                      ))}
                    </ul>
                  </div>
                )}

                {/* Message Composer */}
                <div className="bg-gray-800/50 rounded-xl p-6 border border-gray-700">
                  <h3 className="text-sm font-semibold text-gray-400 mb-3">Your Message:</h3>
                  <textarea
                    value={message}
                    onChange={(e) => setMessage(e.target.value)}
                    placeholder="Type your message..."
                    className="w-full h-48 px-4 py-3 bg-gray-700 text-white rounded-lg border border-gray-600 focus:border-blue-500 focus:outline-none resize-none"
                    maxLength={activeTask.constraints.max_length || 500}
                  />
                  <div className="flex justify-between items-center mt-3">
                    <span className="text-sm text-gray-400">
                      {message.length} / {activeTask.constraints.max_length || 500} characters
                    </span>
                    <div className="flex gap-3">
                      <HintButton sessionId={sessionId} taskId={activeTask.id} />
                      <button
                        onClick={handleSubmit}
                        disabled={!message.trim() || (activeTask.constraints.tone && !selectedTone)}
                        className="px-6 py-3 bg-purple-600 hover:bg-purple-700 disabled:bg-gray-600 disabled:cursor-not-allowed rounded-lg font-semibold transition flex items-center gap-2"
                      >
                        <Send className="w-4 h-4" />
                        Send Message
                      </button>
                    </div>
                  </div>
                </div>
              </>
            ) : (
              <div className="bg-gray-800/50 rounded-xl p-12 border border-gray-700 text-center">
                <div className="text-6xl mb-4">✅</div>
                <div className="text-xl font-bold mb-2">All Communications Sent</div>
                <div className="text-gray-400">No pending messages at this time</div>
              </div>
            )}
          </div>
        </div>

        {/* Task Queue */}
        {tasks.length > 1 && (
          <div className="mt-6 p-4 bg-gray-800/30 rounded-xl border border-gray-700">
            <h3 className="text-sm font-semibold text-gray-400 mb-2">Pending Messages</h3>
            <div className="flex gap-2 overflow-x-auto">
              {tasks.slice(1).map((task) => (
                <div
                  key={task.id}
                  className="px-4 py-2 bg-gray-700 rounded-lg text-sm whitespace-nowrap"
                >
                  📧 {task.constraints.recipient}
                </div>
              ))}
            </div>
          </div>
        )}
      </div>
    </div>
  );
};

export default CommunicationInterface;
