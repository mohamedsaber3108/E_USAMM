import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { motion } from 'framer-motion';
import { useTranslation } from 'react-i18next';
import api from '../api/client';
import { Bdi } from '@/components/ui/Bdi';
import { DirIcon } from '@/components/ui/DirIcon';
import { fmtNumber } from '@/lib/formatAdmin';
import { useAdminGuard, AdminLoadingSkeleton } from '@/components/admin/AdminShared';
import {
  Loader2,
  Check,
  AlertTriangle,
  Sparkles,
  ShieldCheck,
  ShieldAlert,
  ArrowLeft,
  ChevronDown,
  ChevronUp,
} from 'lucide-react';

interface GenerationConfig {
  domain: string;
  specialization: string;
  difficulty: 'beginner' | 'intermediate' | 'advanced';
  simulation_type: string;
  duration_weeks?: number;
  learning_objectives: string[];
  scenario_context: string;
}

interface QualityBreakdown {
  phase_variety: number;
  choice_diversity: number;
  consequence_depth: number;
  ai_prompt_quality: number;
  objective_alignment: number;
}

interface QualityInfo {
  passed: boolean;
  total_score: number;
  min_score: number;
  breakdown: QualityBreakdown;
  recommendations: string[];
}

interface ArabicQualityInfo {
  passed: boolean;
  score: number;
  summary: string;
  issues: { category: string; severity: string; location: string; detail: string }[];
}

interface PhasePreview {
  id: number;
  title: string;
  title_ar: string;
  input_mode: string;
  is_terminal: boolean;
}

interface PreviewData {
  preview_id: string;
  title: string;
  title_ar: string;
  description: string;
  description_ar: string;
  slug: string;
  learner_role: string;
  phases_count: number;
  phases: PhasePreview[];
  endings_count: number;
  quality: QualityInfo;
  arabic_quality: ArabicQualityInfo;
}

interface ConfirmResult {
  id: number;
  slug: string;
  title: string;
  phases_count: number;
  message: string;
}

type Step = 'form' | 'preview' | 'confirmed';

export default function AdminSimulationGenerator() {
  const navigate = useNavigate();
  const { t, i18n } = useTranslation();
  const lang = i18n.language;
  const { isLoading: authLoading, isAdmin } = useAdminGuard();

  const [config, setConfig] = useState<GenerationConfig>({
    domain: '',
    specialization: '',
    difficulty: 'intermediate',
    simulation_type: 'scenario',
    learning_objectives: [''],
    scenario_context: '',
  });
  const [step, setStep] = useState<Step>('form');
  const [generating, setGenerating] = useState(false);
  const [confirming, setConfirming] = useState(false);
  const [preview, setPreview] = useState<PreviewData | null>(null);
  const [result, setResult] = useState<ConfirmResult | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [showRecommendations, setShowRecommendations] = useState(false);

  if (authLoading) return <AdminLoadingSkeleton statCards={0} />;
  if (!isAdmin) { navigate('/'); return null; }

  const handleGenerate = async () => {
    setGenerating(true);
    setError(null);
    setPreview(null);

    try {
      const response = await api.post('/api/v1/simulations/admin/generate/', config);
      setPreview(response.data);
      setStep('preview');
    } catch (err: any) {
      setError(err.response?.data?.error || t('adminSimGenerator.errors.generate'));
    } finally {
      setGenerating(false);
    }
  };

  const handleConfirm = async () => {
    if (!preview) return;
    setConfirming(true);
    setError(null);

    try {
      const response = await api.post('/api/v1/simulations/admin/generate/confirm/', {
        preview_id: preview.preview_id,
      });
      setResult(response.data);
      setStep('confirmed');
    } catch (err: any) {
      setError(err.response?.data?.error || t('adminSimGenerator.errors.confirm'));
    } finally {
      setConfirming(false);
    }
  };

  const handleBack = () => {
    setStep('form');
    setPreview(null);
    setError(null);
  };

  const handleReset = () => {
    setStep('form');
    setPreview(null);
    setResult(null);
    setError(null);
    setConfig({
      domain: '',
      specialization: '',
      difficulty: 'intermediate',
      simulation_type: 'scenario',
      learning_objectives: [''],
      scenario_context: '',
    });
  };

  const levelLabel = (v: string) => {
    if (v === 'beginner') return t('adminSimGenerator.levels.beginner');
    if (v === 'intermediate') return t('adminSimGenerator.levels.intermediate');
    if (v === 'advanced') return t('adminSimGenerator.levels.advanced');
    return v;
  };

  const inputModeLabel = (v: string) => {
    if (v === 'choice') return t('adminSimGenerator.inputModes.choice');
    if (v === 'text') return t('adminSimGenerator.inputModes.text');
    if (v === 'ai_chat') return t('adminSimGenerator.inputModes.ai_chat');
    if (v === 'mixed') return t('adminSimGenerator.inputModes.mixed');
    return v;
  };

  const scoreColor = (score: number, max: number) => {
    const pct = score / max;
    if (pct >= 0.7) return 'text-green-600 dark:text-green-400';
    if (pct >= 0.4) return 'text-yellow-600 dark:text-yellow-400';
    return 'text-red-600 dark:text-red-400';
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
              {t('adminSimGenerator.title')}
            </h1>
          </div>

          {/* Step indicator */}
          <div className="flex items-center gap-2 mb-8">
            {([t('adminSimGenerator.steps.configure'), t('adminSimGenerator.steps.review'), t('adminSimGenerator.steps.done')] as const).map((label, i) => {
              const stepIdx = i;
              const currentIdx = step === 'form' ? 0 : step === 'preview' ? 1 : 2;
              const isActive = stepIdx === currentIdx;
              const isDone = stepIdx < currentIdx;
              return (
                <div key={label} className="flex items-center gap-2">
                  {i > 0 && (
                    <div
                      className={`h-px w-8 ${
                        isDone || isActive ? 'bg-purple-500' : 'bg-gray-300 dark:bg-gray-600'
                      }`}
                    />
                  )}
                  <div
                    className={`flex items-center gap-1.5 px-3 py-1 rounded-full text-sm font-medium ${
                      isActive
                        ? 'bg-purple-100 dark:bg-purple-900/30 text-purple-700 dark:text-purple-300'
                        : isDone
                          ? 'bg-green-100 dark:bg-green-900/30 text-green-700 dark:text-green-300'
                          : 'bg-gray-100 dark:bg-gray-700 text-gray-500 dark:text-gray-400'
                    }`}
                  >
                    {isDone && <Check className="w-3.5 h-3.5" />}
                    {label}
                  </div>
                </div>
              );
            })}
          </div>

          {/* ===================== STEP 1: FORM ===================== */}
          {step === 'form' && (
            <div className="space-y-6">
              <div>
                <label htmlFor="sg-domain" className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-2">
                  {t('adminSimGenerator.form.domain')}
                </label>
                <select
                  id="sg-domain"
                  value={config.domain}
                  onChange={(e) => setConfig({ ...config, domain: e.target.value })}
                  className="w-full px-4 py-2 border border-gray-300 dark:border-gray-600 rounded-lg bg-white dark:bg-gray-700 text-gray-900 dark:text-white"
                >
                  <option value="">{t('adminSimGenerator.form.selectDomain')}</option>
                  <option value="marketing">{t('adminSimGenerator.domains.marketing')}</option>
                  <option value="ai-ml">{t('adminSimGenerator.domains.aiMl')}</option>
                  <option value="programming">{t('adminSimGenerator.domains.programming')}</option>
                  <option value="product">{t('adminSimGenerator.domains.product')}</option>
                  <option value="design">{t('adminSimGenerator.domains.design')}</option>
                  <option value="business">{t('adminSimGenerator.domains.business')}</option>
                  <option value="data">{t('adminSimGenerator.domains.data')}</option>
                  <option value="cybersecurity">{t('adminSimGenerator.domains.cybersecurity')}</option>
                  <option value="soft-skills">{t('adminSimGenerator.domains.softSkills')}</option>
                </select>
              </div>

              <div>
                <label htmlFor="sg-spec" className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-2">
                  {t('adminSimGenerator.form.specialization')}
                </label>
                <input
                  id="sg-spec"
                  type="text"
                  value={config.specialization}
                  onChange={(e) => setConfig({ ...config, specialization: e.target.value })}
                  placeholder={t('adminSimGenerator.form.specializationPlaceholder')}
                  className="w-full px-4 py-2 border border-gray-300 dark:border-gray-600 rounded-lg bg-white dark:bg-gray-700 text-gray-900 dark:text-white"
                />
              </div>

              <div>
                <span className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-2">
                  {t('adminSimGenerator.form.difficulty')}
                </span>
                <div className="flex gap-4">
                  {(['beginner', 'intermediate', 'advanced'] as const).map((level) => (
                    <button
                      key={level}
                      onClick={() => setConfig({ ...config, difficulty: level })}
                      className={`px-6 py-2 rounded-lg font-medium transition-colors ${
                        config.difficulty === level
                          ? 'bg-blue-600 text-white'
                          : 'bg-gray-200 dark:bg-gray-700 text-gray-900 dark:text-white hover:bg-gray-300 dark:hover:bg-gray-600'
                      }`}
                    >
                      {levelLabel(level)}
                    </button>
                  ))}
                </div>
              </div>

              <div>
                <label htmlFor="sg-type" className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-2">
                  {t('adminSimGenerator.form.simulationType')}
                </label>
                <select
                  id="sg-type"
                  value={config.simulation_type}
                  onChange={(e) => setConfig({ ...config, simulation_type: e.target.value })}
                  className="w-full px-4 py-2 border border-gray-300 dark:border-gray-600 rounded-lg bg-white dark:bg-gray-700 text-gray-900 dark:text-white"
                >
                  <option value="scenario">{t('adminSimGenerator.types.scenario')}</option>
                  <option value="debug">{t('adminSimGenerator.types.debug')}</option>
                  <option value="incident">{t('adminSimGenerator.types.incident')}</option>
                  <option value="conversation">{t('adminSimGenerator.types.conversation')}</option>
                  <option value="campaign">{t('adminSimGenerator.types.campaign')}</option>
                  <option value="case_study">{t('adminSimGenerator.types.caseStudy')}</option>
                  <option value="audit">{t('adminSimGenerator.types.audit')}</option>
                  <option value="build">{t('adminSimGenerator.types.build')}</option>
                </select>
              </div>

              <div>
                <span className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-2">
                  {t('adminSimGenerator.form.objectives')}
                </span>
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
                      placeholder={t('adminSimGenerator.form.objectivePlaceholder')}
                      aria-label={t('adminSimGenerator.form.objectiveN', { n: fmtNumber(idx + 1, lang) })}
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
                        aria-label={t('adminSimGenerator.form.addObjective')}
                        className="px-4 py-2 bg-green-600 hover:bg-green-700 text-white rounded-lg font-medium"
                      >
                        +
                      </button>
                    )}
                  </div>
                ))}
              </div>

              <div>
                <label htmlFor="sg-context" className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-2">
                  {t('adminSimGenerator.form.context')}
                </label>
                <textarea
                  id="sg-context"
                  value={config.scenario_context}
                  onChange={(e) => setConfig({ ...config, scenario_context: e.target.value })}
                  rows={4}
                  placeholder={t('adminSimGenerator.form.contextPlaceholder')}
                  className="w-full px-4 py-2 border border-gray-300 dark:border-gray-600 rounded-lg bg-white dark:bg-gray-700 text-gray-900 dark:text-white"
                />
              </div>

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
                    {t('adminSimGenerator.form.generating')}
                  </>
                ) : (
                  <>
                    <Sparkles className="w-6 h-6" />
                    {t('adminSimGenerator.form.generate')}
                  </>
                )}
              </motion.button>

              {error && (
                <motion.div
                  initial={{ opacity: 0, y: -10 }}
                  animate={{ opacity: 1, y: 0 }}
                  className="p-4 bg-red-50 dark:bg-red-900/20 border border-red-200 dark:border-red-800 rounded-lg flex items-start gap-3"
                >
                  <AlertTriangle className="w-5 h-5 text-red-600 mt-0.5" />
                  <div className="flex-1">
                    <h3 className="font-semibold text-red-900 dark:text-red-200 mb-1">
                      {t('adminSimGenerator.errors.failedTitle')}
                    </h3>
                    <p className="text-sm text-red-700 dark:text-red-300">{error}</p>
                  </div>
                </motion.div>
              )}
            </div>
          )}

          {/* ===================== STEP 2: PREVIEW ===================== */}
          {step === 'preview' && preview && (
            <motion.div
              initial={{ opacity: 0, x: 20 }}
              animate={{ opacity: 1, x: 0 }}
              className="space-y-6"
            >
              <button
                onClick={handleBack}
                className="flex items-center gap-2 text-sm text-gray-600 dark:text-gray-400 hover:text-gray-900 dark:hover:text-white"
              >
                <DirIcon><ArrowLeft className="w-4 h-4" /></DirIcon>
                {t('adminSimGenerator.preview.backToForm')}
              </button>

              {/* Title & description */}
              <div className="border border-gray-200 dark:border-gray-700 rounded-lg p-5">
                <h2 className="text-xl font-bold text-gray-900 dark:text-white mb-1">
                  <Bdi>{preview.title}</Bdi>
                </h2>
                {preview.title_ar && (
                  <p className="text-lg text-gray-600 dark:text-gray-400 mb-3" dir="rtl">
                    {preview.title_ar}
                  </p>
                )}
                <p className="text-gray-700 dark:text-gray-300 text-sm">
                  <Bdi>{preview.description}</Bdi>
                </p>
                <div className="mt-3 flex flex-wrap gap-2 text-xs">
                  <span className="px-2 py-1 bg-purple-100 dark:bg-purple-900/30 text-purple-700 dark:text-purple-300 rounded">
                    {t('adminSimGenerator.preview.phasesCount', { n: fmtNumber(preview.phases_count, lang) })}
                  </span>
                  <span className="px-2 py-1 bg-blue-100 dark:bg-blue-900/30 text-blue-700 dark:text-blue-300 rounded">
                    {t('adminSimGenerator.preview.endingsCount', { n: fmtNumber(preview.endings_count, lang) })}
                  </span>
                  {preview.learner_role && (
                    <span className="px-2 py-1 bg-gray-100 dark:bg-gray-700 text-gray-700 dark:text-gray-300 rounded">
                      {t('adminSimGenerator.preview.role')}: <Bdi>{preview.learner_role}</Bdi>
                    </span>
                  )}
                </div>
              </div>

              {/* Quality Score Card */}
              <div
                className={`border rounded-lg p-5 ${
                  preview.quality.passed
                    ? 'border-green-200 dark:border-green-800 bg-green-50 dark:bg-green-900/10'
                    : 'border-red-200 dark:border-red-800 bg-red-50 dark:bg-red-900/10'
                }`}
              >
                <div className="flex items-center gap-3 mb-4">
                  {preview.quality.passed ? (
                    <ShieldCheck className="w-6 h-6 text-green-600" />
                  ) : (
                    <ShieldAlert className="w-6 h-6 text-red-600" />
                  )}
                  <div>
                    <h3 className="font-bold text-gray-900 dark:text-white">
                      {t('adminSimGenerator.quality.score')}: <Bdi dir="ltr">{fmtNumber(preview.quality.total_score, lang)}/{fmtNumber(115, lang)}</Bdi>
                    </h3>
                    <p className="text-sm text-gray-600 dark:text-gray-400">
                      {preview.quality.passed
                        ? t('adminSimGenerator.quality.passes')
                        : t('adminSimGenerator.quality.below', { n: fmtNumber(preview.quality.min_score, lang) })}
                    </p>
                  </div>
                </div>

                <div className="grid grid-cols-2 sm:grid-cols-3 gap-3 mb-4">
                  {(
                    [
                      [t('adminSimGenerator.quality.phaseVariety'), preview.quality.breakdown.phase_variety, 25],
                      [t('adminSimGenerator.quality.choiceDiversity'), preview.quality.breakdown.choice_diversity, 25],
                      [t('adminSimGenerator.quality.consequenceDepth'), preview.quality.breakdown.consequence_depth, 25],
                      [t('adminSimGenerator.quality.aiPromptQuality'), preview.quality.breakdown.ai_prompt_quality, 25],
                      [t('adminSimGenerator.quality.objectiveAlignment'), preview.quality.breakdown.objective_alignment, 15],
                    ] as const
                  ).map(([label, score, max]) => (
                    <div
                      key={label}
                      className="bg-white dark:bg-gray-800 rounded-lg p-3 text-center"
                    >
                      <div className={`text-lg font-bold ${scoreColor(score, max)}`}>
                        <Bdi dir="ltr">{fmtNumber(score, lang)}/{fmtNumber(max, lang)}</Bdi>
                      </div>
                      <div className="text-xs text-gray-500 dark:text-gray-400">{label}</div>
                    </div>
                  ))}
                </div>

                {preview.quality.recommendations.length > 0 && (
                  <div>
                    <button
                      onClick={() => setShowRecommendations(!showRecommendations)}
                      className="flex items-center gap-1 text-sm font-medium text-gray-700 dark:text-gray-300 hover:text-gray-900 dark:hover:text-white"
                    >
                      {showRecommendations ? (
                        <ChevronUp className="w-4 h-4" />
                      ) : (
                        <ChevronDown className="w-4 h-4" />
                      )}
                      {preview.quality.recommendations.length > 1
                        ? t('adminSimGenerator.quality.recommendationsMany', { n: fmtNumber(preview.quality.recommendations.length, lang) })
                        : t('adminSimGenerator.quality.recommendationsOne')}
                    </button>
                    {showRecommendations && (
                      <ul className="mt-2 space-y-1 text-sm text-gray-600 dark:text-gray-400">
                        {preview.quality.recommendations.map((rec, i) => (
                          <li key={i} className="flex items-start gap-2">
                            <span className="text-yellow-500 mt-0.5">*</span>
                            <Bdi>{rec}</Bdi>
                          </li>
                        ))}
                      </ul>
                    )}
                  </div>
                )}
              </div>

              {/* Arabic Quality */}
              {preview.arabic_quality && (
                <div
                  className={`border rounded-lg p-4 text-sm ${
                    preview.arabic_quality.passed
                      ? 'border-green-200 dark:border-green-800'
                      : 'border-red-200 dark:border-red-800'
                  }`}
                >
                  <div className="flex items-center gap-2 mb-1">
                    {preview.arabic_quality.passed ? (
                      <Check className="w-4 h-4 text-green-600" />
                    ) : (
                      <AlertTriangle className="w-4 h-4 text-red-600" />
                    )}
                    <span className="font-medium text-gray-900 dark:text-white">
                      {t('adminSimGenerator.quality.arabic')}: <Bdi>{preview.arabic_quality.summary}</Bdi>
                    </span>
                  </div>
                  {preview.arabic_quality.issues.length > 0 && (
                    <ul className="mt-2 space-y-1 text-gray-600 dark:text-gray-400">
                      {preview.arabic_quality.issues.map((issue, i) => (
                        <li key={i} className="flex items-start gap-2">
                          <span
                            className={
                              issue.severity === 'block' ? 'text-red-500' : 'text-yellow-500'
                            }
                          >
                            {issue.severity === 'block' ? 'x' : '!'}
                          </span>
                          <span>
                            <strong><Bdi>{issue.location}</Bdi></strong>: <Bdi>{issue.detail}</Bdi>
                          </span>
                        </li>
                      ))}
                    </ul>
                  )}
                </div>
              )}

              {/* Phases list */}
              <div className="border border-gray-200 dark:border-gray-700 rounded-lg p-5">
                <h3 className="font-bold text-gray-900 dark:text-white mb-3">
                  {t('adminSimGenerator.preview.phases', { n: fmtNumber(preview.phases.length, lang) })}
                </h3>
                <div className="space-y-2">
                  {preview.phases.map((phase, i) => (
                    <div
                      key={i}
                      className="flex items-center justify-between px-3 py-2 bg-gray-50 dark:bg-gray-700/50 rounded-lg"
                    >
                      <div className="flex items-center gap-3">
                        <span className="text-xs font-mono text-gray-400 w-6"><Bdi>{fmtNumber(phase.id, lang)}</Bdi></span>
                        <div>
                          <div className="text-sm font-medium text-gray-900 dark:text-white">
                            <Bdi>{phase.title}</Bdi>
                          </div>
                          {phase.title_ar && (
                            <div
                              className="text-xs text-gray-500 dark:text-gray-400"
                              dir="rtl"
                            >
                              {phase.title_ar}
                            </div>
                          )}
                        </div>
                      </div>
                      <div className="flex items-center gap-2 text-xs">
                        <span className="px-2 py-0.5 bg-blue-100 dark:bg-blue-900/30 text-blue-700 dark:text-blue-300 rounded">
                          {inputModeLabel(phase.input_mode)}
                        </span>
                        {phase.is_terminal && (
                          <span className="px-2 py-0.5 bg-orange-100 dark:bg-orange-900/30 text-orange-700 dark:text-orange-300 rounded">
                            {t('adminSimGenerator.preview.terminal')}
                          </span>
                        )}
                      </div>
                    </div>
                  ))}
                </div>
              </div>

              {/* Action buttons */}
              <div className="flex gap-4">
                <button
                  onClick={handleBack}
                  className="flex-1 py-3 rounded-lg font-semibold border border-gray-300 dark:border-gray-600 text-gray-700 dark:text-gray-300 hover:bg-gray-100 dark:hover:bg-gray-700"
                >
                  {t('adminSimGenerator.preview.regenerate')}
                </button>
                <motion.button
                  onClick={handleConfirm}
                  disabled={confirming}
                  whileHover={{ scale: confirming ? 1 : 1.02 }}
                  whileTap={{ scale: confirming ? 1 : 0.98 }}
                  className={`flex-1 py-3 rounded-lg font-semibold flex items-center justify-center gap-2 ${
                    confirming
                      ? 'bg-gray-400 cursor-not-allowed'
                      : preview.quality.passed
                        ? 'bg-green-600 hover:bg-green-700 text-white'
                        : 'bg-yellow-600 hover:bg-yellow-700 text-white'
                  }`}
                >
                  {confirming ? (
                    <>
                      <Loader2 className="w-5 h-5 animate-spin" />
                      {t('adminSimGenerator.preview.saving')}
                    </>
                  ) : preview.quality.passed ? (
                    <>
                      <Check className="w-5 h-5" />
                      {t('adminSimGenerator.preview.confirm')}
                    </>
                  ) : (
                    <>
                      <AlertTriangle className="w-5 h-5" />
                      {t('adminSimGenerator.preview.saveAnyway')}
                    </>
                  )}
                </motion.button>
              </div>

              {error && (
                <motion.div
                  initial={{ opacity: 0, y: -10 }}
                  animate={{ opacity: 1, y: 0 }}
                  className="p-4 bg-red-50 dark:bg-red-900/20 border border-red-200 dark:border-red-800 rounded-lg flex items-start gap-3"
                >
                  <AlertTriangle className="w-5 h-5 text-red-600 mt-0.5" />
                  <p className="text-sm text-red-700 dark:text-red-300">{error}</p>
                </motion.div>
              )}
            </motion.div>
          )}

          {/* ===================== STEP 3: CONFIRMED ===================== */}
          {step === 'confirmed' && result && (
            <motion.div
              initial={{ opacity: 0, y: -10 }}
              animate={{ opacity: 1, y: 0 }}
              className="p-6 bg-green-50 dark:bg-green-900/20 border border-green-200 dark:border-green-800 rounded-lg"
            >
              <div className="flex items-center gap-3 mb-4">
                <Check className="w-6 h-6 text-green-600" />
                <h3 className="font-bold text-green-900 dark:text-green-200 text-lg">
                  {t('adminSimGenerator.done.created')}
                </h3>
              </div>
              <div className="space-y-3">
                <div>
                  <span className="text-sm font-medium text-gray-700 dark:text-gray-300">
                    {t('adminSimGenerator.done.titleLabel')}
                  </span>
                  <p className="text-gray-900 dark:text-white font-semibold"><Bdi>{result.title}</Bdi></p>
                </div>
                <div>
                  <span className="text-sm font-medium text-gray-700 dark:text-gray-300">
                    {t('adminSimGenerator.done.slug')}
                  </span>
                  <p className="text-gray-900 dark:text-white font-mono"><Bdi dir="ltr">{result.slug}</Bdi></p>
                </div>
                <div>
                  <span className="text-sm font-medium text-gray-700 dark:text-gray-300">
                    {t('adminSimGenerator.done.phases')}
                  </span>
                  <p className="text-gray-900 dark:text-white"><Bdi>{fmtNumber(result.phases_count, lang)}</Bdi></p>
                </div>
                <p className="text-sm text-gray-600 dark:text-gray-400">
                  <Bdi>{result.message}</Bdi>
                </p>
                <div className="flex gap-3 mt-4">
                  <a
                    href={`/admin/simulations/template/${result.id}/`}
                    target="_blank"
                    rel="noopener noreferrer"
                    className="px-6 py-2 bg-blue-600 hover:bg-blue-700 text-white rounded-lg font-medium"
                  >
                    {t('adminSimGenerator.done.review')}
                  </a>
                  <button
                    onClick={handleReset}
                    className="px-6 py-2 border border-gray-300 dark:border-gray-600 rounded-lg font-medium text-gray-700 dark:text-gray-300 hover:bg-gray-100 dark:hover:bg-gray-700"
                  >
                    {t('adminSimGenerator.done.another')}
                  </button>
                </div>
              </div>
            </motion.div>
          )}
        </motion.div>
      </div>
    </div>
  );
}
