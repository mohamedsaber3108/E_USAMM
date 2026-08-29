import { useParams, useNavigate } from 'react-router-dom';
import ResultScreen from '../components/simulation/ResultScreen';
import { useState, useEffect } from 'react';
import { simulationService } from '../services/simulationService';

export default function SimulationResultPage() {
  const { sessionId } = useParams<{ sessionId: string }>();
  const navigate = useNavigate();
  const [score, setScore] = useState<number>(0);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const fetchSession = async () => {
      try {
        const result = await simulationService.getResult(Number(sessionId));
        setScore(result.final_score);
      } catch {
        setScore(0);
      } finally {
        setLoading(false);
      }
    };
    fetchSession();
  }, [sessionId]);

  if (loading) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-gray-900">
        <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-white" />
      </div>
    );
  }

  return (
    <ResultScreen
      sessionId={Number(sessionId)}
      score={score}
      onRetry={() => navigate('/simulations')}
      onBackToList={() => navigate('/simulations')}
    />
  );
}
