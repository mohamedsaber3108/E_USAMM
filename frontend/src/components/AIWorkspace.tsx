import { useState, useRef, useEffect, useCallback } from 'react';
import { Button } from '@/components/ui/button';
import client from '@/api/client';
import { useTranslation } from 'react-i18next';

interface Message {
  role: 'user' | 'assistant' | 'system';
  content: string;
  timestamp?: string;
}

interface Evaluation {
  score: number;
  passed: boolean;
  strengths: string[];
  improvements: string[];
  feedback: string;
  next_steps: string[];
  xp_awarded: number;
}

interface AIWorkspaceProps {
  cardId: number;
  cardType: string;
  cardTitle: string;
  onEvaluationComplete?: (evaluation: Evaluation) => void;
  submission?: string;

}

export default function AIWorkspace({
  cardId,
  cardType,
  cardTitle,
  onEvaluationComplete,
  submission,

}: AIWorkspaceProps) {
  const [messages, setMessages] = useState<Message[]>([]);
  const [input, setInput] = useState('');
  const [isLoading, setIsLoading] = useState(false);
  const [evaluation, setEvaluation] = useState<Evaluation | null>(null);
  const [hintLevel, setHintLevel] = useState(0);
  const [attempts, setAttempts] = useState(0);
  const [bestScore, setBestScore] = useState<number | null>(null);
  const [isExpanded, setIsExpanded] = useState(true);
  const messagesEndRef = useRef<HTMLDivElement>(null);
  const { i18n } = useTranslation();
  const isAr = i18n.language?.startsWith('ar');

  // Load history on mount
  useEffect(() => {
    loadHistory();
  }, [cardId]);

  // Auto-scroll
  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages]);

  const loadHistory = async () => {
    try {
      const res = await client.get(`/workspace/${cardId}/history/`);
      if (res.data.messages?.length) {
        setMessages(res.data.messages);
      }
      setAttempts(res.data.attempts || 0);
      setBestScore(res.data.best_score);
    } catch (error) {
      console.error('Failed to load workspace history:', error);
    }
  };

  const sendMessage = useCallback(async () => {
    if (!input.trim() || isLoading) return;

    const userMsg: Message = { role: 'user', content: input };
    setMessages(prev => [...prev, userMsg]);
    setInput('');
    setIsLoading(true);

    try {
      const res = await client.post(`/workspace/${cardId}/chat/`, { message: input });
      const assistantMsg: Message = { role: 'assistant', content: res.data.response };
      setMessages(prev => [...prev, assistantMsg]);
    } catch {
      setMessages(prev => [...prev, { role: 'assistant', content: 'Sorry, I had trouble responding. Please try again.' }]);
    } finally {
      setIsLoading(false);
    }
  }, [input, cardId, isLoading]);

  const submitForEvaluation = async (answer?: string) => {
    const toSubmit = answer || submission || '';
    if (!toSubmit) return;

    setIsLoading(true);
    try {
      const payload: any = {};
      // Detect if it's code (JSON with code field) or text
      try {
        const parsed = JSON.parse(toSubmit);
        if (parsed.code) {
          payload.code = parsed.code;
          payload.output = parsed.output || '';
        } else {
          payload.answer = toSubmit;
        }
      } catch {
        payload.answer = toSubmit;
      }

      const res = await client.post(`/workspace/${cardId}/evaluate/`, payload);
      const eval_data = res.data.evaluation;
      setEvaluation(eval_data);
      setAttempts(res.data.attempts);
      setBestScore(res.data.best_score);

      // Add to messages
      setMessages(prev => [...prev, {
        role: 'assistant',
        content: `📊 **Evaluation (Score: ${eval_data.score}/100)**\n\n${eval_data.feedback}`,
      }]);

      if (onEvaluationComplete) {
        onEvaluationComplete(eval_data);
      }
    } catch {
      setMessages(prev => [...prev, { role: 'assistant', content: 'Evaluation failed. Please try again.' }]);
    } finally {
      setIsLoading(false);
    }
  };

  const getHint = async () => {
    const nextLevel = Math.min(hintLevel + 1, 3);
    setHintLevel(nextLevel);
    setIsLoading(true);

    try {
      const res = await client.post(`/workspace/${cardId}/hint/?lang=${i18n.language}`, { level: nextLevel });
      setMessages(prev => [...prev, {
        role: 'assistant',
        content: `💡 **${isAr ? 'تلميح' : 'Hint'} (${nextLevel}/3):** ${res.data.hint}`,
      }]);
    } catch {
      setMessages(prev => [...prev, { role: 'assistant', content: isAr ? 'تعذر الحصول على التلميح. حاول مرة أخرى.' : 'Could not get hint. Please try again.' }]);
    } finally {
      setIsLoading(false);
    }
  };

  const clearHistory = async () => {
    try {
      await client.delete(`/workspace/${cardId}/history/`);
      setMessages([]);
      setEvaluation(null);
      setHintLevel(0);
    } catch (error) {
      console.error('Failed to clear workspace history:', error);
    }
  };

  return (
    <div className="border rounded-xl bg-gradient-to-b from-indigo-50 to-white dark:from-gray-800 dark:to-gray-900 overflow-hidden">
      {/* Header */}
      <div
        className="flex items-center justify-between px-4 py-3 bg-indigo-600 dark:bg-indigo-700 text-white cursor-pointer"
        onClick={() => setIsExpanded(!isExpanded)}
      >
        <div className="flex items-center gap-2">
          <span className="text-lg">🤖</span>
          <span className="font-semibold text-sm">{isAr ? 'مساحة العمل الذكية' : 'AI Workspace'}</span>
          {bestScore !== null && (
            <span className="text-xs bg-white/20 px-2 py-0.5 rounded-full">
              {isAr ? 'أفضل نتيجة' : 'Best'}: {bestScore}/100
            </span>
          )}
        </div>
        <div className="flex items-center gap-2">
          {attempts > 0 && (
            <span className="text-xs opacity-80">{attempts} {isAr ? 'محاولات' : 'attempts'}</span>
          )}
          <span className="text-xs">{isExpanded ? '▼' : '▶'}</span>
        </div>
      </div>

      {isExpanded && (
        <div className="flex flex-col h-[400px]">
          {/* Messages area */}
          <div className="flex-1 overflow-y-auto p-3 space-y-3">
            {messages.length === 0 && (
              <div className="text-center text-gray-400 dark:text-gray-500 py-8">
                <p className="text-2xl mb-2">🎓</p>
                <p className="text-sm">
                  {isAr
                    ? 'مرحباً! اسألني أي شيء عن هذا الدرس أو أرسل إجابتك للتقييم.'
                    : `Hi! Ask me anything about "${cardTitle}" or submit your answer for evaluation.`}
                </p>
              </div>
            )}
            {messages.map((msg, i) => (
              <div
                key={i}
                className={`flex ${msg.role === 'user' ? 'justify-end' : 'justify-start'}`}
              >
                <div
                  className={`max-w-[85%] rounded-xl px-3 py-2 text-sm whitespace-pre-wrap ${
                    msg.role === 'user'
                      ? 'bg-indigo-600 text-white rounded-br-sm'
                      : 'bg-gray-100 dark:bg-gray-700 text-gray-800 dark:text-gray-200 rounded-bl-sm'
                  }`}
                >
                  {msg.content}
                </div>
              </div>
            ))}
            {isLoading && (
              <div className="flex justify-start">
                <div className="bg-gray-100 dark:bg-gray-700 rounded-xl px-4 py-2">
                  <div className="flex gap-1">
                    <span className="w-2 h-2 bg-gray-400 rounded-full animate-bounce" style={{ animationDelay: '0ms' }} />
                    <span className="w-2 h-2 bg-gray-400 rounded-full animate-bounce" style={{ animationDelay: '150ms' }} />
                    <span className="w-2 h-2 bg-gray-400 rounded-full animate-bounce" style={{ animationDelay: '300ms' }} />
                  </div>
                </div>
              </div>
            )}
            <div ref={messagesEndRef} />
          </div>

          {/* Evaluation badge */}
          {evaluation && (
            <div className={`mx-3 mb-2 p-3 rounded-lg text-sm ${
              evaluation.passed ? 'bg-green-50 dark:bg-green-900/20 border border-green-200 dark:border-green-800' : 'bg-amber-50 dark:bg-amber-900/20 border border-amber-200 dark:border-amber-800'
            }`}>
              <div className="flex items-center justify-between mb-1">
                <span className="font-semibold">
                  {evaluation.passed ? '✅' : '🔄'} Score: {evaluation.score}/100
                </span>
                <span className="text-xs font-medium text-indigo-600 dark:text-indigo-400">
                  +{evaluation.xp_awarded} XP
                </span>
              </div>
              {evaluation.strengths.length > 0 && (
                <p className="text-xs text-green-700 dark:text-green-400">
                  💪 {evaluation.strengths.join(', ')}
                </p>
              )}
              {evaluation.improvements.length > 0 && (
                <p className="text-xs text-amber-700 dark:text-amber-400 mt-1">
                  📝 {evaluation.improvements.join(', ')}
                </p>
              )}
            </div>
          )}

          {/* Action buttons */}
          <div className="flex items-center gap-2 px-3 py-2 border-t dark:border-gray-700">
            <Button
              size="sm"
              variant="outline"
              onClick={getHint}
              disabled={isLoading || hintLevel >= 3}
              className="text-xs h-7"
            >
              💡 {isAr ? 'تلميح' : 'Hint'} {hintLevel > 0 && `(${hintLevel}/3)`}
            </Button>
            {submission && (
              <Button
                size="sm"
                onClick={() => submitForEvaluation()}
                disabled={isLoading}
                className="text-xs h-7 bg-emerald-600 hover:bg-emerald-700 text-white"
              >
                📊 {isAr ? 'تقييم' : 'Evaluate'}
              </Button>
            )}
            <Button
              size="sm"
              variant="ghost"
              onClick={clearHistory}
              className="text-xs h-7 ms-auto opacity-60"
            >
              🔄 {isAr ? 'جديد' : 'Reset'}
            </Button>
          </div>

          {/* Input */}
          <div className="flex gap-2 px-3 pb-3">
            <input
              type="text"
              value={input}
              onChange={(e) => setInput(e.target.value)}
              onKeyDown={(e) => e.key === 'Enter' && !e.shiftKey && sendMessage()}
              placeholder={isAr ? 'اسأل أي سؤال...' : 'Ask anything about this card...'}
              className="flex-1 border rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-indigo-500 dark:bg-gray-800 dark:border-gray-600 dark:text-white"
              disabled={isLoading}
              dir={isAr ? 'rtl' : 'ltr'}
            />
            <Button
              size="sm"
              onClick={sendMessage}
              disabled={!input.trim() || isLoading}
              className="bg-indigo-600 hover:bg-indigo-700 text-white h-9 px-3"
            >
              {isAr ? '↵' : '→'}
            </Button>
          </div>
        </div>
      )}
    </div>
  );
}
