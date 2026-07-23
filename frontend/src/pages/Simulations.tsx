import { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { motion } from 'framer-motion';
import { simulationService, SimulationTemplate } from '../services/simulationService';
import { dynamicSimulationService } from '../services/dynamicSimulationService';
import { Play, Clock, Trophy, TrendingUp, Zap } from 'lucide-react';
import api from '../api/client';
import { useLanguage } from '../contexts/LanguageContext';

interface Domain {
  id: number;
  name: string;
  slug: string;
}

const Simulations = () => {
  const navigate = useNavigate();
  const { language } = useLanguage();
  const [templates, setTemplates] = useState<SimulationTemplate[]>([]);
  const [domains, setDomains] = useState<Domain[]>([]);
  const [loading, setLoading] = useState(true);
  const [filter, setFilter] = useState<{
    domain?: string;
    difficulty?: string;
    type?: string;
    mode?: 'guided' | 'dynamic';
  }>({});

  useEffect(() => {
    api.get('/domains/').then((res) => {
      setDomains(res.data);
    }).catch(() => {});
  }, []);

  useEffect(() => {
    const fetchTemplates = async () => {
      setLoading(true);
      try {
        const data = await simulationService.getTemplates(filter);
        setTemplates(data);
      } catch (error) {
        console.error('Failed to fetch simulations:', error);
      } finally {
        setLoading(false);
      }
    };

    fetchTemplates();
  }, [filter]);

  const handleStartSimulation = async (template: SimulationTemplate) => {
    if (template.simulation_mode === 'dynamic') {
      try {
        const session = await dynamicSimulationService.startSimulation({
          template_slug: template.slug,
          seniority_level: 'mid',
          language: language // استخدام لغة المستخدم / Use user's language
        });
        navigate(`/simulations/dynamic/${session.id}`);
      } catch (error: any) {
        console.error('Failed to start dynamic simulation:', error);
        const status = error?.response?.status;
        if (status === 401 || status === 403) {
          alert('Please log in to start a simulation.');
          navigate('/login');
        } else {
          const msg = error?.response?.data?.error || 'Failed to start simulation. Please try again.';
          alert(msg);
        }
      }
    } else {
      navigate(`/simulations/play/${template.slug}`);
    }
  };

  const difficultyColors: Record<string, string> = {
    beginner: 'bg-green-500/20 text-green-400 border-green-500/30',
    intermediate: 'bg-yellow-500/20 text-yellow-400 border-yellow-500/30',
    advanced: 'bg-red-500/20 text-red-400 border-red-500/30',
  };

  return (
    <div className="min-h-screen bg-gray-50 dark:bg-gray-900">
      <div className="container mx-auto px-4 py-12">
        {/* Header */}
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          className="text-center mb-12"
        >
          <h1 className="text-5xl font-bold text-gray-900 dark:text-white mb-4">
            Digital Simulations
          </h1>
          <p className="text-xl text-gray-600 dark:text-gray-400 max-w-3xl mx-auto">
            Practice real-world decision-making in immersive scenarios.
            Learn by doing, not just watching.
          </p>
        </motion.div>

        {/* Filters */}
        <div className="flex gap-4 mb-8 flex-wrap justify-center">
          <select
            value={filter.domain || ''}
            onChange={(e) =>
              setFilter({ ...filter, domain: e.target.value || undefined })
            }
            className="px-4 py-2 rounded-lg bg-white dark:bg-gray-800 border border-gray-300 dark:border-gray-700 text-gray-900 dark:text-white"
          >
            <option value="">All Domains</option>
            {domains.map((d) => (
              <option key={d.slug} value={d.slug}>
                {d.name}
              </option>
            ))}
          </select>

          <select
            value={filter.difficulty || ''}
            onChange={(e) =>
              setFilter({ ...filter, difficulty: e.target.value || undefined })
            }
            className="px-4 py-2 rounded-lg bg-white dark:bg-gray-800 border border-gray-300 dark:border-gray-700 text-gray-900 dark:text-white"
          >
            <option value="">All Difficulties</option>
            <option value="beginner">Beginner</option>
            <option value="intermediate">Intermediate</option>
            <option value="advanced">Advanced</option>
          </select>

          <select
            value={filter.type || ''}
            onChange={(e) =>
              setFilter({ ...filter, type: e.target.value || undefined })
            }
            className="px-4 py-2 rounded-lg bg-white dark:bg-gray-800 border border-gray-300 dark:border-gray-700 text-gray-900 dark:text-white"
          >
            <option value="">All Types</option>
            <option value="scenario">Decision Scenario</option>
            <option value="debug">Debug Challenge</option>
            <option value="incident">Incident Response</option>
            <option value="conversation">Negotiation</option>
          </select>

          <select
            value={filter.mode || ''}
            onChange={(e) =>
              setFilter({ ...filter, mode: e.target.value as 'guided' | 'dynamic' | undefined })
            }
            className="px-4 py-2 rounded-lg bg-white dark:bg-gray-800 border border-gray-300 dark:border-gray-700 text-gray-900 dark:text-white"
          >
            <option value="">All Modes</option>
            <option value="guided">Guided (Story-Based)</option>
            <option value="dynamic">Dynamic (AI-Powered)</option>
          </select>
        </div>

        {/* Loading State */}
        {loading && (
          <div className="text-center py-12">
            <div className="w-12 h-12 border-4 border-blue-500 border-t-transparent rounded-full animate-spin mx-auto mb-4" />
            <p className="text-gray-600 dark:text-gray-400">
              Loading simulations...
            </p>
          </div>
        )}

        {/* Simulations Grid */}
        {!loading && (
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
            {templates.map((template, idx) => (
              <motion.div
                key={template.id}
                initial={{ opacity: 0, y: 20 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ delay: idx * 0.1 }}
                className="bg-white dark:bg-gray-800 rounded-xl overflow-hidden border border-gray-200 dark:border-gray-700 hover:shadow-xl transition-shadow"
              >
                {/* Thumbnail */}
                <div className={`relative h-48 flex items-center justify-center ${
                  template.simulation_mode === 'dynamic'
                    ? 'bg-gradient-to-br from-purple-600 to-pink-600'
                    : 'bg-gradient-to-br from-blue-600 to-purple-600'
                }`}>
                  {template.thumbnail ? (
                    <img
                      src={template.thumbnail}
                      alt={template.title}
                      className="w-full h-full object-cover"
                    />
                  ) : (
                    <div className="text-white text-6xl opacity-50">
                      {template.simulation_mode === 'dynamic' ? '⚡' : '🎯'}
                    </div>
                  )}

                  {/* Mode Badge */}
                  {template.simulation_mode === 'dynamic' && (
                    <div className="absolute top-3 left-3 px-3 py-1 rounded-full bg-purple-500/90 text-white border border-purple-300/50 text-xs font-semibold uppercase flex items-center gap-1">
                      <Zap className="w-3 h-3" />
                      AI-Powered
                    </div>
                  )}

                  {/* Difficulty Badge */}
                  <div
                    className={`absolute top-3 right-3 px-3 py-1 rounded-full border text-xs font-semibold uppercase ${
                      difficultyColors[template.difficulty] ||
                      difficultyColors.intermediate
                    }`}
                  >
                    {template.difficulty}
                  </div>
                </div>

                {/* Content */}
                <div className="p-6">
                  {template.domain_name && (
                    <span className="inline-block px-2 py-0.5 mb-2 text-xs font-medium rounded bg-blue-100 dark:bg-blue-900/30 text-blue-700 dark:text-blue-300">
                      {template.domain_name}
                    </span>
                  )}
                  <h3 className="text-xl font-bold text-gray-900 dark:text-white mb-2">
                    {template.title}
                  </h3>

                  <p className="text-gray-600 dark:text-gray-400 text-sm mb-4 line-clamp-2">
                    {template.description}
                  </p>

                  {/* Meta Info */}
                  <div className="flex items-center gap-4 text-sm text-gray-500 dark:text-gray-400 mb-4">
                    <div className="flex items-center gap-1">
                      <Clock className="w-4 h-4" />
                      <span>{template.estimated_minutes}min</span>
                    </div>

                    <div className="flex items-center gap-1">
                      <Trophy className="w-4 h-4" />
                      <span>{template.xp_reward} XP</span>
                    </div>

                    {template.completion_count > 0 && (
                      <div className="flex items-center gap-1">
                        <TrendingUp className="w-4 h-4" />
                        <span>{template.completion_count} plays</span>
                      </div>
                    )}
                  </div>

                  {/* Start Button */}
                  <button
                    onClick={() => handleStartSimulation(template)}
                    className={`w-full flex items-center justify-center gap-2 px-6 py-3 text-white rounded-lg font-semibold transition ${
                      template.simulation_mode === 'dynamic'
                        ? 'bg-purple-600 hover:bg-purple-700'
                        : 'bg-blue-600 hover:bg-blue-700'
                    }`}
                  >
                    <Play className="w-5 h-5" />
                    {template.simulation_mode === 'dynamic' ? 'Start Dynamic Sim' : 'Start Simulation'}
                  </button>
                </div>
              </motion.div>
            ))}
          </div>
        )}

        {/* Empty State */}
        {!loading && templates.length === 0 && (
          <div className="text-center py-12">
            <div className="text-6xl mb-4">🎮</div>
            <h3 className="text-2xl font-bold text-gray-900 dark:text-white mb-2">
              No simulations found
            </h3>
            <p className="text-gray-600 dark:text-gray-400">
              Try adjusting your filters or check back later.
            </p>
          </div>
        )}
      </div>
    </div>
  );
};

export default Simulations;
