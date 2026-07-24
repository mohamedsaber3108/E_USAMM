/**
 * Admin: AI Simulation Generator
 * 
 * Tool for administrators to generate high-quality simulations using AI.
 * Follows structured methodology to ensure consistency and quality.
 */

import { useState } from 'react';
import { motion } from 'framer-motion';
import api from '../api/client';
import { Loader2, Check, AlertTriangle, Sparkles } from 'lucide-react';

interface GenerationConfig {
  domain: string;
  specialization: string;
  difficulty: 'beginner' | 'intermediate' | 'advanced';
  simulation_type: string;
  duration_weeks?: number;
  learning_objectives: string[];
  scenario_context: string;
}

export default function AdminSimulationGenerator() {
  const [config, setConfig] = useState<GenerationConfig>({
    domain: '',
    specialization: '',
    difficulty: 'intermediate',
    simulation_type: 'scenario',
    learning_objectives: [''],
    scenario_context: '',
  });
  const [generating, setGenerating] = useState(false);
  const [result, setResult] = useState<any>(null);
  const [error, setError] = useState<string | null>(null);

  const handleGenerate = async () => {
    setGenerating(true);
    setError(null);
    setResult(null);

    try {
      const response = await api.post('/api/v1/simulations/admin/generate/', config);
      setResult(response.data);
    } catch (err: any) {
      setError(err.response?.data?.error || 'Generation failed');
    } finally {
      setGenerating(false);
    }
  };

  return (
    <div className="min-h-screen bg-gray-50 dark:bg-gray-900 py-12">
      <div className="container mx-auto px-4 max-w-4xl">
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          className="bg-white dark:bg-gray-800 rounded-xl p-8 shadow-lg"
        >
          <div className="flex items-center gap-3 mb-8">
            <Sparkles className="w-8 h-8 text-purple-600" />
            <h1 className="text-3xl font-bold text-gray-900 dark:text-white">
              AI Simulation Generator
            </h1>
          </div>

          <div className="space-y-6">
            {/* Domain Selection */}
            <div>
              <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-2">
                Domain *
              </label>
              <select
                value={config.domain}
                onChange={(e) => setConfig({ ...config, domain: e.target.value })}
                className="w-full px-4 py-2 border border-gray-300 dark:border-gray-600 rounded-lg bg-white dark:bg-gray-700 text-gray-900 dark:text-white"
              >
                <option value="">Select Domain</option>
                <option value="marketing">Marketing</option>
                <option value="ai-ml">AI & Machine Learning</option>
                <option value="programming">Programming</option>
                <option value="product">Product Management</option>
                <option value="design">UI/UX Design</option>
                <option value="business">Business</option>
                <option value="data">Data & Analytics</option>
                <option value="cybersecurity">Cybersecurity</option>
                <option value="soft-skills">Soft Skills</option>
              </select>
            </div>

            {/* Specialization */}
            <div>
              <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-2">
                Specialization *
              </label>
              <input
                type="text"
                value={config.specialization}
                onChange={(e) =>
                  setConfig({ ...config, specialization: e.target.value })
                }
                placeholder="e.g., Performance Marketing, Prompt Engineering"
                className="w-full px-4 py-2 border border-gray-300 dark:border-gray-600 rounded-lg bg-white dark:bg-gray-700 text-gray-900 dark:text-white"
              />
            </div>

            {/* Difficulty */}
            <div>
              <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-2">
                Difficulty *
              </label>
              <div className="flex gap-4">
                {['beginner', 'intermediate', 'advanced'].map((level) => (
                  <button
                    key={level}
                    onClick={() =>
                      setConfig({
                        ...config,
                        difficulty: level as any,
                      })
                    }
                    className={`px-6 py-2 rounded-lg font-medium transition-colors ${
                      config.difficulty === level
                        ? 'bg-blue-600 text-white'
                        : 'bg-gray-200 dark:bg-gray-700 text-gray-900 dark:text-white hover:bg-gray-300 dark:hover:bg-gray-600'
                    }`}
                  >
                    {level.charAt(0).toUpperCase() + level.slice(1)}
                  </button>
                ))}
              </div>
            </div>

            {/* Simulation Type */}
            <div>
              <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-2">
                Simulation Type *
              </label>
              <select
                value={config.simulation_type}
                onChange={(e) =>
                  setConfig({ ...config, simulation_type: e.target.value })
                }
                className="w-full px-4 py-2 border border-gray-300 dark:border-gray-600 rounded-lg bg-white dark:bg-gray-700 text-gray-900 dark:text-white"
              >
                <option value="scenario">Decision Scenario</option>
                <option value="debug">Debug Challenge</option>
                <option value="incident">Incident Response</option>
                <option value="conversation">Negotiation/Conversation</option>
                <option value="campaign">Campaign Builder</option>
                <option value="case_study">Case Study</option>
                <option value="audit">Audit/Review</option>
                <option value="build">Build/Create</option>
              </select>
            </div>

            {/* Learning Objectives */}
            <div>
              <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-2">
                Learning Objectives *
              </label>
              {config.learning_objectives.map((obj, idx) => (
                <div key={idx} className="flex gap-2 mb-2">
                  <input
                    type="text"
                    value={obj}
                    onChange={(e) => {
                      const newObjs = [...config.learning_objectives];
                      newObjs[idx] = e.target.value;
                      setConfig({ ...config, learning_objectives: newObjs });
                    }}
                    placeholder="e.g., Evaluate marketing metrics and optimize campaigns"
                    className="flex-1 px-4 py-2 border border-gray-300 dark:border-gray-600 rounded-lg bg-white dark:bg-gray-700 text-gray-900 dark:text-white"
                  />
                  {idx === config.learning_objectives.length - 1 && (
                    <button
                      onClick={() =>
                        setConfig({
                          ...config,
                          learning_objectives: [...config.learning_objectives, ''],
                        })
                      }
                      className="px-4 py-2 bg-green-600 hover:bg-green-700 text-white rounded-lg font-medium"
                    >
                      +
                    </button>
                  )}
                </div>
              ))}
            </div>

            {/* Scenario Context */}
            <div>
              <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-2">
                Scenario Context (optional)
              </label>
              <textarea
                value={config.scenario_context}
                onChange={(e) =>
                  setConfig({ ...config, scenario_context: e.target.value })
                }
                rows={4}
                placeholder="Provide additional context for the scenario (company type, industry, constraints, etc.)"
                className="w-full px-4 py-2 border border-gray-300 dark:border-gray-600 rounded-lg bg-white dark:bg-gray-700 text-gray-900 dark:text-white"
              />
            </div>

            {/* Generate Button */}
            <motion.button
              onClick={handleGenerate}
              disabled={generating || !config.domain || !config.specialization}
              whileHover={{ scale: generating ? 1 : 1.02 }}
              whileTap={{ scale: generating ? 1 : 0.98 }}
              className={`w-full py-4 rounded-lg font-semibold text-lg flex items-center justify-center gap-3 ${
                generating || !config.domain || !config.specialization
                  ? 'bg-gray-400 cursor-not-allowed'
                  : 'bg-gradient-to-r from-purple-600 to-blue-600 hover:from-purple-700 hover:to-blue-700 text-white'
              }`}
            >
              {generating ? (
                <>
                  <Loader2 className="w-6 h-6 animate-spin" />
                  Generating Simulation...
                </>
              ) : (
                <>
                  <Sparkles className="w-6 h-6" />
                  Generate Simulation
                </>
              )}
            </motion.button>

            {/* Error Display */}
            {error && (
              <motion.div
                initial={{ opacity: 0, y: -10 }}
                animate={{ opacity: 1, y: 0 }}
                className="p-4 bg-red-50 dark:bg-red-900/20 border border-red-200 dark:border-red-800 rounded-lg flex items-start gap-3"
              >
                <AlertTriangle className="w-5 h-5 text-red-600 mt-0.5" />
                <div className="flex-1">
                  <h3 className="font-semibold text-red-900 dark:text-red-200 mb-1">
                    Generation Failed
                  </h3>
                  <p className="text-sm text-red-700 dark:text-red-300">{error}</p>
                </div>
              </motion.div>
            )}

            {/* Success Result */}
            {result && (
              <motion.div
                initial={{ opacity: 0, y: -10 }}
                animate={{ opacity: 1, y: 0 }}
                className="p-6 bg-green-50 dark:bg-green-900/20 border border-green-200 dark:border-green-800 rounded-lg"
              >
                <div className="flex items-center gap-3 mb-4">
                  <Check className="w-6 h-6 text-green-600" />
                  <h3 className="font-bold text-green-900 dark:text-green-200 text-lg">
                    Simulation Generated Successfully!
                  </h3>
                </div>
                <div className="space-y-3">
                  <div>
                    <span className="text-sm font-medium text-gray-700 dark:text-gray-300">
                      Title:
                    </span>
                    <p className="text-gray-900 dark:text-white font-semibold">
                      {result.title}
                    </p>
                  </div>
                  <div>
                    <span className="text-sm font-medium text-gray-700 dark:text-gray-300">
                      Slug:
                    </span>
                    <p className="text-gray-900 dark:text-white font-mono">
                      {result.slug}
                    </p>
                  </div>
                  <div>
                    <span className="text-sm font-medium text-gray-700 dark:text-gray-300">
                      Phases:
                    </span>
                    <p className="text-gray-900 dark:text-white">{result.phases_count}</p>
                  </div>
                  <a
                    href={`/admin/simulations/template/${result.id}/`}
                    target="_blank"
                    rel="noopener noreferrer"
                    className="inline-block mt-4 px-6 py-2 bg-blue-600 hover:bg-blue-700 text-white rounded-lg font-medium"
                  >
                    Review in Admin
                  </a>
                </div>
              </motion.div>
            )}
          </div>
        </motion.div>
      </div>
    </div>
  );
}