import { useState } from 'react';
import { withSimA11y } from './SimA11y';
import { motion, AnimatePresence } from 'framer-motion';
import {
  Calendar, TrendingUp, Award, Users, Briefcase,
  CheckCircle, Clock, Star, ChevronRight, Target,
  Trophy, Zap, X
} from 'lucide-react';
import { useTranslation } from 'react-i18next';

interface Milestone {
  week: number;
  title: string;
  achieved: boolean;
  icon: string;
}

interface Project {
  id: string;
  name: string;
  status: 'active' | 'completed' | 'pending';
  progress: number;
  priority: 'high' | 'medium' | 'low';
}

interface Stakeholder {
  id: string;
  name: string;
  role: string;
  trust_level: number;
  mood: 'happy' | 'neutral' | 'concerned' | 'angry';
}

interface CareerMapPanelProps {
  currentWeek: number;
  totalWeeks: number;
  score: number;
  seniority: string;
  milestones: Milestone[];
  projects: Project[];
  stakeholders: Stakeholder[];
  onClose: () => void;
}

export const CareerMapPanel: React.FC<CareerMapPanelProps> = ({
  currentWeek,
  totalWeeks,
  score,
  seniority,
  milestones,
  projects,
  stakeholders,
  onClose
}) => {
  const { t } = useTranslation();
  const [activeTab, setActiveTab] = useState<'timeline' | 'projects' | 'relationships'>('timeline');

  const progressPercentage = (currentWeek / totalWeeks) * 100;
  const seniorityProgress = getSeniorityProgress(seniority);

  return (
    <motion.div
      initial={{ x: '100%' }}
      animate={{ x: 0 }}
      exit={{ x: '100%' }}
      transition={{ type: 'spring', damping: 25 }}
      className="fixed right-0 top-0 h-full w-full sm:w-96 bg-gray-900 border-l border-gray-700 shadow-2xl z-[70] overflow-y-auto"
    >
      {/* Header */}
      <div className="sticky top-0 bg-gray-900 border-b border-gray-700 p-4 flex items-center justify-between z-10">
        <div className="flex items-center gap-2">
          <Target className="w-5 h-5 text-blue-400" />
          <h2 className="text-xl font-bold">Career Map</h2>
        </div>
        <button
          onClick={onClose}
          aria-label={t('p27A11y.closePanel')}
          className="p-2 hover:bg-gray-800 rounded-lg transition"
        >
          <X className="w-5 h-5" />
        </button>
      </div>

      {/* Score & Seniority */}
      <div className="p-4 space-y-4">
        <div className="bg-gradient-to-r from-blue-600 to-purple-600 rounded-xl p-4">
          <div className="flex items-center justify-between mb-2">
            <span className="text-sm text-blue-100">Current Score</span>
            <Trophy className="w-5 h-5 text-yellow-300" />
          </div>
          <div className="text-3xl font-bold">{score}</div>
        </div>

        {/* Seniority Progress */}
        <div className="bg-gray-800/50 rounded-xl p-4 border border-gray-700">
          <div className="flex items-center justify-between mb-3">
            <div>
              <div className="text-sm text-gray-400">Career Level</div>
              <div className="text-lg font-bold capitalize">{seniority}</div>
            </div>
            <TrendingUp className="w-5 h-5 text-green-400" />
          </div>
          <div className="w-full bg-gray-700 rounded-full h-2">
            <div
              className="bg-gradient-to-r from-green-500 to-blue-500 h-2 rounded-full transition-all duration-500"
              style={{ width: `${seniorityProgress}%` }}
            />
          </div>
          <div className="text-xs text-gray-400 mt-1">{seniorityProgress}% to next level</div>
        </div>
      </div>

      {/* Tabs */}
      <div className="flex border-b border-gray-700">
        <button
          onClick={() => setActiveTab('timeline')}
          className={`flex-1 px-4 py-3 text-sm font-medium transition ${
            activeTab === 'timeline'
              ? 'text-blue-400 border-b-2 border-blue-400'
              : 'text-gray-400 hover:text-white'
          }`}
        >
          <Calendar className="w-4 h-4 inline me-2" />
          Timeline
        </button>
        <button
          onClick={() => setActiveTab('projects')}
          className={`flex-1 px-4 py-3 text-sm font-medium transition ${
            activeTab === 'projects'
              ? 'text-blue-400 border-b-2 border-blue-400'
              : 'text-gray-400 hover:text-white'
          }`}
        >
          <Briefcase className="w-4 h-4 inline me-2" />
          Projects
        </button>
        <button
          onClick={() => setActiveTab('relationships')}
          className={`flex-1 px-4 py-3 text-sm font-medium transition ${
            activeTab === 'relationships'
              ? 'text-blue-400 border-b-2 border-blue-400'
              : 'text-gray-400 hover:text-white'
          }`}
        >
          <Users className="w-4 h-4 inline me-2" />
          People
        </button>
      </div>

      {/* Content */}
      <div className="p-4">
        {activeTab === 'timeline' && (
          <TimelineView
            currentWeek={currentWeek}
            totalWeeks={totalWeeks}
            milestones={milestones}
            progressPercentage={progressPercentage}
          />
        )}

        {activeTab === 'projects' && (
          <ProjectsView projects={projects} />
        )}

        {activeTab === 'relationships' && (
          <RelationshipsView stakeholders={stakeholders} />
        )}
      </div>
    </motion.div>
  );
};

// Timeline View Component
const TimelineView: React.FC<{
  currentWeek: number;
  totalWeeks: number;
  milestones: Milestone[];
  progressPercentage: number;
}> = ({ currentWeek, totalWeeks, milestones, progressPercentage }) => {
  return (
    <div className="space-y-6">
      {/* Progress Bar */}
      <div>
        <div className="flex items-center justify-between mb-2">
          <span className="text-sm text-gray-400">Journey Progress</span>
          <span className="text-sm font-bold">{currentWeek} / {totalWeeks} weeks</span>
        </div>
        <div className="w-full bg-gray-700 rounded-full h-3">
          <div
            className="bg-gradient-to-r from-blue-500 via-purple-500 to-pink-500 h-3 rounded-full transition-all duration-500"
            style={{ width: `${progressPercentage}%` }}
          />
        </div>
      </div>

      {/* Milestones */}
      <div>
        <h3 className="text-sm font-semibold text-gray-400 mb-3 flex items-center gap-2">
          <Award className="w-4 h-4" />
          Milestones
        </h3>
        <div className="space-y-3">
          {milestones.map((milestone, idx) => (
            <motion.div
              key={idx}
              initial={{ opacity: 0, x: -20 }}
              animate={{ opacity: 1, x: 0 }}
              transition={{ delay: idx * 0.1 }}
              className={`flex items-start gap-3 p-3 rounded-lg border ${
                milestone.achieved
                  ? 'bg-green-900/20 border-green-500/30'
                  : milestone.week <= currentWeek
                  ? 'bg-yellow-900/20 border-yellow-500/30'
                  : 'bg-gray-800/50 border-gray-700'
              }`}
            >
              <div className={`w-8 h-8 rounded-full flex items-center justify-center ${
                milestone.achieved
                  ? 'bg-green-600'
                  : milestone.week <= currentWeek
                  ? 'bg-yellow-600'
                  : 'bg-gray-700'
              }`}>
                {milestone.achieved ? (
                  <CheckCircle className="w-5 h-5" />
                ) : (
                  <Clock className="w-5 h-5" />
                )}
              </div>
              <div className="flex-1">
                <div className="font-medium text-sm">{milestone.title}</div>
                <div className="text-xs text-gray-400">Week {milestone.week}</div>
              </div>
              {milestone.achieved && (
                <Trophy className="w-4 h-4 text-yellow-400" />
              )}
            </motion.div>
          ))}
        </div>
      </div>
    </div>
  );
};

// Projects View Component
const ProjectsView: React.FC<{ projects: Project[] }> = ({ projects }) => {
  const getStatusColor = (status: string) => {
    switch (status) {
      case 'completed': return 'bg-green-900/20 border-green-500/30 text-green-400';
      case 'active': return 'bg-blue-900/20 border-blue-500/30 text-blue-400';
      case 'pending': return 'bg-gray-800/50 border-gray-700 text-gray-400';
      default: return 'bg-gray-800/50 border-gray-700 text-gray-400';
    }
  };

  const getPriorityColor = (priority: string) => {
    switch (priority) {
      case 'high': return 'text-red-400';
      case 'medium': return 'text-yellow-400';
      case 'low': return 'text-green-400';
      default: return 'text-gray-400';
    }
  };

  return (
    <div className="space-y-3">
      {projects.length === 0 ? (
        <div className="text-center py-8 text-gray-500">
          <Briefcase className="w-12 h-12 mx-auto mb-2 opacity-50" />
          <p>No active projects yet</p>
        </div>
      ) : (
        projects.map((project, idx) => (
          <motion.div
            key={project.id}
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ delay: idx * 0.1 }}
            className={`p-4 rounded-lg border ${getStatusColor(project.status)}`}
          >
            <div className="flex items-start justify-between mb-3">
              <div className="flex-1">
                <h4 className="font-semibold">{project.name}</h4>
                <div className="flex items-center gap-2 mt-1">
                  <span className={`text-xs ${getPriorityColor(project.priority)}`}>
                    {project.priority.toUpperCase()}
                  </span>
                  <span className="text-xs text-gray-500">•</span>
                  <span className="text-xs text-gray-400 capitalize">{project.status}</span>
                </div>
              </div>
              {project.status === 'completed' && (
                <CheckCircle className="w-5 h-5 text-green-400" />
              )}
            </div>
            {project.status === 'active' && (
              <div>
                <div className="flex items-center justify-between mb-1">
                  <span className="text-xs text-gray-400">Progress</span>
                  <span className="text-xs font-bold">{project.progress}%</span>
                </div>
                <div className="w-full bg-gray-700 rounded-full h-2">
                  <div
                    className="bg-blue-500 h-2 rounded-full transition-all duration-500"
                    style={{ width: `${project.progress}%` }}
                  />
                </div>
              </div>
            )}
          </motion.div>
        ))
      )}
    </div>
  );
};

// Relationships View Component
const RelationshipsView: React.FC<{ stakeholders: Stakeholder[] }> = ({ stakeholders }) => {
  const getMoodEmoji = (mood: string) => {
    switch (mood) {
      case 'happy': return '😊';
      case 'neutral': return '😐';
      case 'concerned': return '😟';
      case 'angry': return '😠';
      default: return '😐';
    }
  };

  const getTrustColor = (trust: number) => {
    if (trust >= 70) return 'text-green-400 bg-green-900/20';
    if (trust >= 40) return 'text-yellow-400 bg-yellow-900/20';
    return 'text-red-400 bg-red-900/20';
  };

  return (
    <div className="space-y-3">
      {stakeholders.length === 0 ? (
        <div className="text-center py-8 text-gray-500">
          <Users className="w-12 h-12 mx-auto mb-2 opacity-50" />
          <p>No stakeholders yet</p>
        </div>
      ) : (
        stakeholders.map((stakeholder, idx) => (
          <motion.div
            key={stakeholder.id}
            initial={{ opacity: 0, x: -20 }}
            animate={{ opacity: 1, x: 0 }}
            transition={{ delay: idx * 0.1 }}
            className="bg-gray-800/50 rounded-lg p-4 border border-gray-700"
          >
            <div className="flex items-center gap-3 mb-3">
              <div className="text-3xl">{getMoodEmoji(stakeholder.mood)}</div>
              <div className="flex-1">
                <h4 className="font-semibold">{stakeholder.name}</h4>
                <p className="text-sm text-gray-400">{stakeholder.role}</p>
              </div>
            </div>
            <div>
              <div className="flex items-center justify-between mb-2">
                <span className="text-xs text-gray-400">Trust Level</span>
                <span className={`text-xs font-bold px-2 py-1 rounded ${getTrustColor(stakeholder.trust_level)}`}>
                  {stakeholder.trust_level}%
                </span>
              </div>
              <div className="w-full bg-gray-700 rounded-full h-2">
                <div
                  className={`h-2 rounded-full transition-all duration-500 ${
                    stakeholder.trust_level >= 70
                      ? 'bg-green-500'
                      : stakeholder.trust_level >= 40
                      ? 'bg-yellow-500'
                      : 'bg-red-500'
                  }`}
                  style={{ width: `${stakeholder.trust_level}%` }}
                />
              </div>
            </div>
          </motion.div>
        ))
      )}
    </div>
  );
};

// Helper function
function getSeniorityProgress(seniority: string): number {
  switch (seniority.toLowerCase()) {
    case 'junior': return 33;
    case 'mid': return 66;
    case 'senior': return 100;
    default: return 0;
  }
}

export default withSimA11y(CareerMapPanel, { toggle: false });
