import { useEffect, useState } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { motion } from 'framer-motion';
import { dynamicSimulationService, DynamicSimulationSession } from '../services/dynamicSimulationService';
import DashboardInterface from '../components/simulation/DashboardInterface';
import CommunicationInterface from '../components/simulation/CommunicationInterface';
import WorkspaceInterface from '../components/simulation/WorkspaceInterface';
import AnalysisInterface from '../components/simulation/AnalysisInterface';
import PrioritizationInterface from '../components/simulation/PrioritizationInterface';
import { Clock, CheckCircle, TrendingUp, ArrowRight, Award, Map } from 'lucide-react';
import { useTranslation } from 'react-i18next';
import { AnimatePresence } from 'framer-motion';
import CareerMapPanel from '../components/simulation/CareerMapPanel';

export const DynamicSimulationPlayer = () => {
  const { sessionId } = useParams<{ sessionId: string }>();
  const navigate = useNavigate();
  const { t, i18n } = useTranslation();
  const language = i18n.language;

  const [session, setSession] = useState<DynamicSimulationSession | null>(null);
  const [loading, setLoading] = useState(true);
  const [submitting, setSubmitting] = useState(false);
  const [feedback, setFeedback] = useState<any>(null);
  const [showDebrief, setShowDebrief] = useState(false);
  const [debrief, setDebrief] = useState<any>(null);
  const [showCareerMap, setShowCareerMap] = useState(false);
  const [notification, setNotification] = useState<{ type: 'success' | 'error' | 'info'; message: string } | null>(null);

  const showNotification = (type: 'success' | 'error' | 'info', message: string) => {
    setNotification({ type, message });
    setTimeout(() => setNotification(null), 5000);
  };

  useEffect(() => {
    if (sessionId) {
      loadSession();
    }
  }, [sessionId]);

  const loadSession = async () => {
    try {
      setLoading(true);
      const data = await dynamicSimulationService.getCurrentTasks(parseInt(sessionId!));
      setSession(data);
    } catch (error) {
      console.error('Failed to load session:', error);
      showNotification('error', 'Failed to load simulation session');
      navigate('/simulations');
    } finally {
      setLoading(false);
    }
  };

  const handleSubmitTask = async (taskId: number, response: any) => {
    if (!session || submitting) return;

    try {
      setSubmitting(true);
      const result = await dynamicSimulationService.submitTask(session.id, {
        task_id: taskId,
        response
      });

      const fb = result.feedback || {};
      setFeedback({
        score: fb.score || 0,
        positive_points: fb.positive_points || fb.strengths || [],
        improvement_areas: fb.improvement_areas || fb.weaknesses || [],
        consequences: fb.consequences || []
      });

      // Reload session to get updated state
      setTimeout(async () => {
        setFeedback(null);
        await loadSession();
      }, 3000);
    } catch (error) {
      console.error('Failed to submit task:', error);
      showNotification('error', 'Failed to submit task response');
      await loadSession();
    } finally {
      setSubmitting(false);
    }
  };

  const handleAdvanceTime = async () => {
    if (!session) return;

    try {
      setLoading(true);
      const result = await dynamicSimulationService.advanceTime(session.id);

      if (result.triggered_events && result.triggered_events.length > 0) {
        showNotification('info', `Events: ${result.triggered_events.map(e => e.title).join(', ')}`);
      }

      await loadSession();
    } catch (error: any) {
      console.error('Failed to advance time:', error);
      const msg = error?.response?.data?.error || 'Failed to advance to next period';
      showNotification('error', msg);
      await loadSession();
    } finally {
      setLoading(false);
    }
  };

  const handleCompleteSimulation = async () => {
    if (!session) return;

    try {
      setLoading(true);
      const result = await dynamicSimulationService.completeSimulation(session.id);
      const d = result.debrief || result;
      setDebrief({
        final_score: d.final_score || result.final_score || session.score,
        grade: d.grade || result.grade || 'C',
        xp_earned: d.xp_earned || result.xp_awarded || 0,
        strengths: d.strengths || [],
        weaknesses: d.weaknesses || [],
        recommendations: d.recommendations || [],
        decision_patterns: d.decision_patterns || { strongest_area: 'N/A', risk_profile: 'balanced' },
      });
      setShowDebrief(true);
    } catch (error: any) {
      console.error('Failed to complete simulation:', error);
      const msg = error?.response?.data?.error || 'Failed to complete simulation';
      showNotification('error', msg);
    } finally {
      setLoading(false);
    }
  };

  // Helper to get localized text
  const getLocalizedText = (obj: any, field: string) => {
    if (language === 'ar' && obj[`${field}_ar`]) {
      return obj[`${field}_ar`];
    }
    return obj[field] || '';
  };

  if (loading && !session) {
    return (
      <div className="min-h-screen bg-gray-900 text-white flex items-center justify-center">
        <div className="text-center">
          <div className="animate-spin rounded-full h-16 w-16 border-b-2 border-blue-500 mx-auto mb-4"></div>
          <div className="text-xl">{t('sim.loading')}</div>
        </div>
      </div>
    );
  }

  if (!session) {
    return null;
  }

  // Show debrief
  if (showDebrief && debrief) {
    return (
      <div className="min-h-screen bg-gradient-to-br from-gray-900 via-purple-900 to-gray-900 text-white p-6">
        <div className="max-w-4xl mx-auto">
          <motion.div
            initial={{ scale: 0.9, opacity: 0 }}
            animate={{ scale: 1, opacity: 1 }}
            className="bg-gray-800/50 rounded-xl p-8 border border-gray-700"
          >
            {/* Grade Badge */}
            <div className="text-center mb-8">
              <div className={`inline-flex items-center justify-center w-32 h-32 rounded-full text-6xl font-bold ${
                debrief.grade === 'A' ? 'bg-green-600' :
                debrief.grade === 'B' ? 'bg-blue-600' :
                debrief.grade === 'C' ? 'bg-yellow-600' :
                debrief.grade === 'D' ? 'bg-orange-600' : 'bg-red-600'
              }`}>
                {debrief.grade}
              </div>
              <h1 className="text-4xl font-bold mt-4">{t('debrief.complete')}</h1>
              <div className="text-xl text-gray-400 mt-2">{t('debrief.finalScore')}: {debrief.final_score}</div>
              <div className="flex items-center justify-center gap-2 mt-4">
                <Award className="w-5 h-5 text-yellow-400" />
                <span className="text-lg">+{debrief.xp_earned} {t('debrief.xpEarned')}</span>
              </div>
            </div>

            {/* Strengths */}
            <div className="mb-6">
              <h2 className="text-2xl font-bold mb-3 flex items-center gap-2">
                <CheckCircle className="w-6 h-6 text-green-500" />
                {t('debrief.strengths')}
              </h2>
              <ul className="space-y-2">
                {debrief.strengths.map((strength: string, idx: number) => (
                  <li key={idx} className="flex items-start gap-2">
                    <span className="text-green-500 mt-1">✓</span>
                    <span>{strength}</span>
                  </li>
                ))}
              </ul>
            </div>

            {/* Areas for Improvement */}
            <div className="mb-6">
              <h2 className="text-2xl font-bold mb-3 flex items-center gap-2">
                <TrendingUp className="w-6 h-6 text-yellow-500" />
                {t('debrief.improvements')}
              </h2>
              <ul className="space-y-2">
                {debrief.weaknesses.map((weakness: string, idx: number) => (
                  <li key={idx} className="flex items-start gap-2">
                    <span className="text-yellow-500 mt-1">!</span>
                    <span>{weakness}</span>
                  </li>
                ))}
              </ul>
            </div>

            {/* Decision Patterns */}
            <div className="mb-6 grid grid-cols-1 md:grid-cols-2 gap-4">
              <div className="bg-gray-700/50 rounded-lg p-4">
                <div className="text-sm text-gray-400">{t('debrief.strongestArea')}</div>
                <div className="font-semibold">{debrief.decision_patterns.strongest_area}</div>
              </div>
              <div className="bg-gray-700/50 rounded-lg p-4">
                <div className="text-sm text-gray-400">{t('debrief.riskProfile')}</div>
                <div className="font-semibold">{debrief.decision_patterns.risk_profile}</div>
              </div>
            </div>

            {/* Recommendations */}
            <div className="mb-6">
              <h2 className="text-2xl font-bold mb-3">{t('debrief.recommendations')}</h2>
              <ul className="space-y-2">
                {debrief.recommendations.map((rec: string, idx: number) => (
                  <li key={idx} className="flex items-start gap-2">
                    <span className="text-blue-500 mt-1">→</span>
                    <span>{rec}</span>
                  </li>
                ))}
              </ul>
            </div>

            {/* Actions */}
            <div className="flex gap-4">
              <button
                onClick={() => navigate('/simulations')}
                className="flex-1 px-6 py-3 bg-blue-600 hover:bg-blue-700 rounded-lg font-semibold transition"
              >
                {t('debrief.back')}
              </button>
              <button
                onClick={() => window.location.reload()}
                className="flex-1 px-6 py-3 bg-purple-600 hover:bg-purple-700 rounded-lg font-semibold transition"
              >
                {t('debrief.tryAgain')}
              </button>
            </div>
          </motion.div>
        </div>
      </div>
    );
  }

  // Show feedback overlay
  if (feedback) {
    return (
      <div className="fixed inset-0 bg-black/80 flex items-center justify-center z-50 p-6">
        <motion.div
          initial={{ scale: 0.9, opacity: 0 }}
          animate={{ scale: 1, opacity: 1 }}
          className="bg-gray-800 rounded-xl p-8 max-w-2xl w-full border border-gray-700"
        >
          <h2 className="text-3xl font-bold mb-4">{t('simFeedback.taskComplete')}</h2>
          <div className="text-2xl text-blue-400 mb-6">{t('simPlayer.score')}: {feedback.score}/100</div>

          {feedback.positive_points.length > 0 && (
            <div className="mb-4">
              <h3 className="text-lg font-semibold text-green-400 mb-2">✓ {t('simFeedback.wellDone')}</h3>
              <ul className="list-disc list-inside space-y-1">
                {feedback.positive_points.map((point: string, idx: number) => (
                  <li key={idx} className="text-gray-300">{point}</li>
                ))}
              </ul>
            </div>
          )}

          {feedback.improvement_areas.length > 0 && (
            <div className="mb-4">
              <h3 className="text-lg font-semibold text-yellow-400 mb-2">! {t('simFeedback.consider')}</h3>
              <ul className="list-disc list-inside space-y-1">
                {feedback.improvement_areas.map((area: string, idx: number) => (
                  <li key={idx} className="text-gray-300">{area}</li>
                ))}
              </ul>
            </div>
          )}

          {feedback.consequences.length > 0 && (
            <div className="mb-6">
              <h3 className="text-lg font-semibold text-blue-400 mb-2">→ {t('simFeedback.consequences')}</h3>
              <ul className="list-disc list-inside space-y-1">
                {feedback.consequences.map((cons: string, idx: number) => (
                  <li key={idx} className="text-gray-300">{cons}</li>
                ))}
              </ul>
            </div>
          )}

          <div className="text-center text-gray-400">
            <Clock className="w-6 h-6 mx-auto mb-2" />
            {t('simFeedback.autoContinuing')}
          </div>
        </motion.div>
      </div>
    );
  }

  // Group active tasks by input_type
  const allTasks = session.current_tasks || [];
  const activeTasks = allTasks.filter(t => t.status === 'active');
  const tasksByType = activeTasks.reduce((acc, task) => {
    if (!acc[task.input_type]) acc[task.input_type] = [];
    acc[task.input_type].push(task);
    return acc;
  }, {} as Record<string, typeof activeTasks>);

  const allTasksComplete = activeTasks.length === 0;

  // Render appropriate interface based on task types
  if (tasksByType.allocation || tasksByType.decision) {
    // Derive KPI definitions from world_state.kpi_values
    const kpiDefinitions = Object.entries(session.world_state.kpi_values || {}).map(([id, value]) => ({
      id,
      name: id.replace(/_/g, ' ').replace(/\b\w/g, c => c.toUpperCase()),
      value: typeof value === 'number' ? value : 0,
      unit: id === 'roas' ? 'x' : id === 'cac' ? '$' : '%',
      good: typeof value === 'number' ? value * 1.1 : 80
    }));

    return (
      <>
        <DashboardInterface
          sessionId={session.id}
          kpis={session.world_state.kpi_values}
          kpiDefinitions={kpiDefinitions}
          tasks={[...(tasksByType.allocation || []), ...(tasksByType.decision || [])]}
          companyName={session.world_state.company_context.name}
          week={session.world_state.simulation_week}
          day={session.world_state.simulation_day}
          score={session.score}
          onSubmitTask={handleSubmitTask}
        />
        {allTasksComplete && (
          <AdvanceButton onAdvance={handleAdvanceTime} onComplete={handleCompleteSimulation} />
        )}
      </>
    );
  }

  if (tasksByType.communication) {
    return (
      <>
        <CommunicationInterface
          sessionId={session.id}
          tasks={tasksByType.communication}
          stakeholders={session.world_state.stakeholders}
          onSubmitTask={handleSubmitTask}
        />
        {allTasksComplete && (
          <AdvanceButton onAdvance={handleAdvanceTime} onComplete={handleCompleteSimulation} />
        )}
      </>
    );
  }

  if (tasksByType.creation) {
    return (
      <>
        <WorkspaceInterface
          sessionId={session.id}
          tasks={tasksByType.creation}
          onSubmitTask={handleSubmitTask}
        />
        {allTasksComplete && (
          <AdvanceButton onAdvance={handleAdvanceTime} onComplete={handleCompleteSimulation} />
        )}
      </>
    );
  }

  if (tasksByType.analysis) {
    return (
      <>
        <AnalysisInterface
          sessionId={session.id}
          tasks={tasksByType.analysis}
          onSubmitTask={handleSubmitTask}
        />
        {allTasksComplete && (
          <AdvanceButton onAdvance={handleAdvanceTime} onComplete={handleCompleteSimulation} />
        )}
      </>
    );
  }

  if (tasksByType.prioritization) {
    return (
      <>
        <PrioritizationInterface
          sessionId={session.id}
          tasks={tasksByType.prioritization}
          onSubmitTask={handleSubmitTask}
        />
        {allTasksComplete && (
          <AdvanceButton onAdvance={handleAdvanceTime} onComplete={handleCompleteSimulation} />
        )}
      </>
    );
  }

  // Prepare Career Map data from real session
  const careerMapData = session ? {
    currentWeek: session.world_state.simulation_week || 1,
    totalWeeks: session.template_duration_weeks || 12,
    score: session.score || 0,
    seniority: session.seniority_level || 'mid',
    milestones: (session.world_state.world_log || []).map((entry: any, idx: number) => ({
      week: entry.week || idx + 1,
      title: entry.event || 'Event',
      achieved: (entry.week || idx + 1) <= (session.world_state.simulation_week || 1),
      icon: '🎯'
    })),
    projects: (session.world_state.active_projects || []).map((project: any) => ({
      id: project.id || String(Math.random()),
      name: project.name || 'Project',
      status: project.status || 'active',
      progress: project.progress || (project.status === 'completed' ? 100 : 50),
      priority: project.priority || 'medium'
    })),
    stakeholders: (session.world_state.stakeholders || []).map((s: any) => ({
      id: s.id || String(Math.random()),
      name: s.name || 'Unknown',
      role: s.role || '',
      trust_level: s.trust_level || s.trust || 50,
      mood: s.mood || 'neutral'
    }))
  } : null;

  // No active tasks - show advance button
  return (
    <>
      <div className="min-h-screen bg-gray-900 text-white flex items-center justify-center">
        <div className="text-center">
          <div className="text-6xl mb-4">✅</div>
          <h1 className="text-3xl font-bold mb-4">All Tasks Complete!</h1>
          <p className="text-gray-400 mb-8">Ready to advance to the next period</p>
          <AdvanceButton onAdvance={handleAdvanceTime} onComplete={handleCompleteSimulation} />
        </div>
      </div>

      {/* Notification Toast */}
      <AnimatePresence>
        {notification && (
          <motion.div
            initial={{ opacity: 0, y: -50 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0, y: -50 }}
            className={`fixed top-6 left-1/2 -translate-x-1/2 z-50 px-6 py-3 rounded-lg shadow-lg flex items-center gap-3 max-w-md ${
              notification.type === 'error' ? 'bg-red-600' :
              notification.type === 'success' ? 'bg-green-600' :
              'bg-blue-600'
            }`}
          >
            <span className="text-white text-sm">{notification.message}</span>
            <button onClick={() => setNotification(null)} className="text-white/70 hover:text-white ms-2">✕</button>
          </motion.div>
        )}
      </AnimatePresence>

      {/* Career Map Toggle Button */}
      {session && !showDebrief && !feedback && (
        <button
          onClick={() => setShowCareerMap(true)}
          className="fixed bottom-6 left-6 p-4 bg-purple-600 hover:bg-purple-700 rounded-full shadow-lg transition-all hover:scale-110 z-40"
          title={t('simPlayer.viewCareerMap', 'View Career Map')}
        >
          <Map className="w-6 h-6" />
        </button>
      )}

      {/* Career Map Panel */}
      <AnimatePresence>
        {showCareerMap && careerMapData && (
          <CareerMapPanel
            {...careerMapData}
            onClose={() => setShowCareerMap(false)}
          />
        )}
      </AnimatePresence>
    </>
  );
};

// Helper component for advance/complete buttons
const AdvanceButton = ({
  onAdvance,
  onComplete
}: {
  onAdvance: () => void;
  onComplete: () => void;
}) => {
  const { t } = useTranslation();
  return (
    <div className="fixed bottom-6 right-6 flex gap-4">
      <button
        onClick={onAdvance}
        className="px-6 py-4 bg-blue-600 hover:bg-blue-700 rounded-lg font-semibold text-lg shadow-lg transition flex items-center gap-2"
      >
        <ArrowRight className="w-5 h-5" />
        {t('simPlayer.advance', 'Advance Time')}
      </button>
      <button
        onClick={onComplete}
        className="px-6 py-4 bg-purple-600 hover:bg-purple-700 rounded-lg font-semibold text-lg shadow-lg transition flex items-center gap-2"
      >
        <CheckCircle className="w-5 h-5" />
        {t('simPlayer.complete', 'Complete Simulation')}
      </button>
    </div>
  );
};

export default DynamicSimulationPlayer;
