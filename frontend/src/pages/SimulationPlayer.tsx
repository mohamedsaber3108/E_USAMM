import { useEffect, useCallback, useRef } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import { useMachine } from '@xstate/react';
import { simulationMachine } from '../machines/simulationMachine';
import { simulationService } from '../services/simulationService';
import { dynamicSimulationService } from '../services/dynamicSimulationService';
import NarrativeInterface from '../components/simulation/NarrativeInterface';
import SimulationHUD from '../components/simulation/SimulationHUD';
import ConsequenceReveal from '../components/simulation/ConsequenceReveal';
import ResultScreen from '../components/simulation/ResultScreen';
import { Loader2 } from 'lucide-react';

const SimulationPlayer = () => {
  const { slug } = useParams<{ slug: string }>();
  const navigate = useNavigate();
  const { t } = useTranslation();
  const [state, send] = useMachine(simulationMachine);
  const phaseStartTime = useRef(Date.now());

  // Start simulation on mount
  useEffect(() => {
    if (slug && state.matches('idle')) {
      send({ type: 'START', templateSlug: slug });
    }
  }, [slug]);

  // Handle loading state - fetch from API
  useEffect(() => {
    if (state.matches('loading') && state.context.templateSlug) {
      simulationService
        .startSimulation(state.context.templateSlug)
        .then((data) => {
          if (data.redirect === 'dynamic') {
            dynamicSimulationService.startSimulation({
              template_slug: state.context.templateSlug,
              seniority_level: 'mid'
            }).then((session) => {
              navigate(`/simulations/dynamic/${session.id}`, { replace: true });
            }).catch((err) => {
              send({ type: 'LOAD_ERROR', error: err?.response?.data?.error || 'Failed to start dynamic simulation' });
            });
            return;
          }
          send({ type: 'LOADED', data });
        })
        .catch((err) => {
          const errorMsg = err?.response?.data?.error || err.message || 'Failed to start';
          send({ type: 'LOAD_ERROR', error: errorMsg });
        });
    }
  }, [state.value, state.context.templateSlug]);

  // Reset phase timer when entering active or transitioning states
  useEffect(() => {
    if (state.matches('active') || state.matches('transitioning')) {
      phaseStartTime.current = Date.now();
    }
  }, [state.value]);

  const handleDecision = useCallback(
    (decision: any) => {
      if (!state.context.sessionId) return;
      send({ type: 'DECIDE', decision });

      const decisionType = decision.decision_type || 'choice';
      const { decision_type: _, ...decisionData } = decision;

      const elapsedSeconds = Math.floor((Date.now() - phaseStartTime.current) / 1000);

      simulationService
        .submitDecision(state.context.sessionId, {
          decision_type: decisionType,
          decision_data: decisionData,
          time_spent_seconds: elapsedSeconds,
        })
        .then((data) => send({ type: 'DECISION_RESULT', data }))
        .catch((err) =>
          send({ type: 'DECISION_ERROR', error: err.message || 'Failed' })
        );
    },
    [state.context.sessionId, send]
  );

  const handleHint = useCallback(
    (level: number = 1) => {
      if (!state.context.sessionId) return;
      send({ type: 'REQUEST_HINT', level });

      simulationService
        .requestHint(state.context.sessionId, level)
        .then((data) =>
          send({
            type: 'HINT_RECEIVED',
            hint: data.hint,
            hintsUsed: data.hints_used,
          })
        )
        .catch((err) =>
          send({ type: 'HINT_ERROR', error: err.message || 'Failed' })
        );
    },
    [state.context.sessionId, send]
  );

  const handleContinue = useCallback(() => {
    send({ type: 'CONTINUE' });
  }, [send]);

  const handleAbandon = useCallback(() => {
    if (!state.context.sessionId) return;
    if (confirm('Are you sure you want to abandon this simulation?')) {
      simulationService.abandonSession(state.context.sessionId);
      send({ type: 'ABANDON' });
      navigate('/simulations');
    }
  }, [state.context.sessionId, send, navigate]);

  const handleRetry = useCallback(() => {
    send({ type: 'RETRY' });
  }, [send]);

  const handleBackToList = useCallback(() => {
    navigate('/simulations');
  }, [navigate]);

  // Loading state
  if (state.matches('loading')) {
    return (
      <div className="min-h-screen bg-gray-900 flex items-center justify-center">
        <div className="text-center">
          <Loader2 className="w-12 h-12 animate-spin text-blue-500 mx-auto mb-4" />
          <p className="text-gray-300 text-lg">{t('simulation.loading', 'Initializing simulation...')}</p>
          <p className="text-gray-500 text-sm mt-2">
            {t('simulation.loadingHint', 'AI is generating your scenario...')}
          </p>
        </div>
      </div>
    );
  }

  // Error state
  if (state.matches('error')) {
    return (
      <div className="min-h-screen bg-gray-900 flex items-center justify-center">
        <div className="text-center max-w-md">
          <div className="text-red-500 text-6xl mb-4">!</div>
          <h2 className="text-2xl font-bold text-white mb-2">
            {t('simulation.error', 'Something went wrong')}
          </h2>
          <p className="text-gray-400 mb-6">{state.context.error}</p>
          <div className="flex gap-4 justify-center">
            <button
              onClick={handleRetry}
              className="px-6 py-3 bg-blue-600 text-white rounded-lg hover:bg-blue-700 transition"
            >
              {t('simulation.retry', 'Retry')}
            </button>
            <button
              onClick={handleBackToList}
              className="px-6 py-3 bg-gray-700 text-white rounded-lg hover:bg-gray-600 transition"
            >
              {t('simulation.backToList', 'Back to List')}
            </button>
          </div>
        </div>
      </div>
    );
  }

  // Completed state
  if (state.matches('completed')) {
    return (
      <ResultScreen
        sessionId={state.context.sessionId!}
        score={state.context.score}
        onRetry={handleRetry}
        onBackToList={handleBackToList}
      />
    );
  }

  // Active simulation (includes transitioning)
  return (
    <div className="min-h-screen bg-gradient-to-br from-gray-900 via-gray-800 to-gray-900">
      {/* HUD */}
      <SimulationHUD
        resources={state.context.resources}
        score={state.context.score}
        decisionsMode={state.context.decisionsMode}
        hintsUsed={state.context.hintsUsed}
        currentPhase={state.context.currentPhase}
        onHint={handleHint}
        onAbandon={handleAbandon}
      />

      {/* Main content */}
      <div className="container mx-auto px-4 py-8 pt-24">
        {/* Hint display */}
        {state.context.hintText && (
          <div className="max-w-4xl mx-auto mb-6 bg-yellow-900/30 border border-yellow-600/30 rounded-xl p-4">
            <p className="text-yellow-300 text-sm font-medium mb-1">Hint:</p>
            <p className="text-yellow-100">{state.context.hintText}</p>
          </div>
        )}

        {state.matches('transitioning') && state.context.evaluation ? (
          <ConsequenceReveal
            evaluation={state.context.evaluation}
            onContinue={handleContinue}
          />
        ) : (
          <NarrativeInterface
            narrative={state.context.narrative}
            phase={state.context.currentPhase}
            onDecision={handleDecision}
            isDeciding={state.matches('deciding')}
          />
        )}
      </div>
    </div>
  );
};

export default SimulationPlayer;
