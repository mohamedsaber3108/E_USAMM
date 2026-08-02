import { useState, useEffect, useCallback } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import client from '../api/client';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Progress } from '@/components/ui/progress';
import { Badge } from '@/components/ui/badge';
import { CheckCircle2, XCircle, Clock, Trophy, ArrowLeft, AlertTriangle } from 'lucide-react';

interface AssessmentOption {
  text: string;
  index: number;
}

interface AssessmentQuestion {
  id: number;
  question_type: string;
  question: string;
  difficulty: string;
  points: number;
  options: AssessmentOption[];
}

interface AssessmentInfo {
  assessment_id: number;
  title: string;
  description: string;
  passing_score: number;
  max_attempts: number;
  time_limit_minutes: number;
  question_count: number;
  attempts_used: number;
  attempts_remaining: number | null;
  has_passed: boolean;
  best_score: number | null;
}

interface AttemptData {
  attempt_id: number;
  attempt_number: number;
  status: string;
  started_at: string;
  time_limit_minutes: number;
  questions: AssessmentQuestion[];
}

interface SubmitResult {
  attempt_id: number;
  status: string;
  score: number;
  passing_score: number;
  passed: boolean;
  correct_answers: number;
  total_questions: number;
  time_spent_seconds: number;
  attempts_used: number;
  attempts_remaining: number | null;
  results: Array<{
    question_id: number;
    is_correct: boolean;
    points_earned: number;
    correct_answer?: number[];
    explanation?: string;
  }>;
}

type Phase = 'loading' | 'info' | 'active' | 'results';

export default function CourseAssessment() {
  const { slug } = useParams<{ slug: string }>();
  const { t, i18n } = useTranslation();
  const navigate = useNavigate();
  const isRTL = i18n.language === 'ar';

  const [phase, setPhase] = useState<Phase>('loading');
  const [info, setInfo] = useState<AssessmentInfo | null>(null);
  const [attempt, setAttempt] = useState<AttemptData | null>(null);
  const [answers, setAnswers] = useState<Record<string, number | number[]>>({});
  const [currentIndex, setCurrentIndex] = useState(0);
  const [result, setResult] = useState<SubmitResult | null>(null);
  const [timeLeft, setTimeLeft] = useState<number | null>(null);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState('');

  // Fetch assessment info
  useEffect(() => {
    if (!slug) {
      setError('No course specified');
      setPhase('info');
      return;
    }

    const controller = new AbortController();
    const timeoutId = setTimeout(() => controller.abort(), 10000); // 10s timeout

    client.get(`/courses/${slug}/assessment/`, { signal: controller.signal })
      .then(res => {
        clearTimeout(timeoutId);
        setInfo(res.data);
        setPhase('info');
      })
      .catch(err => {
        clearTimeout(timeoutId);
        if (err.name === 'AbortError' || err.name === 'CanceledError') {
          setError('Request timed out. Please check your connection and try again.');
        } else {
          setError(err.response?.data?.error || 'Failed to load assessment. This course may not have an assessment yet.');
        }
        setPhase('info');
      });

    return () => {
      clearTimeout(timeoutId);
      controller.abort();
    };
  }, [slug]);

  // Timer
  useEffect(() => {
    if (phase !== 'active' || !attempt?.time_limit_minutes) return;
    const deadline = new Date(attempt.started_at).getTime() + attempt.time_limit_minutes * 60000;
    const tick = () => {
      const left = Math.max(0, Math.floor((deadline - Date.now()) / 1000));
      setTimeLeft(left);
      if (left <= 0) handleSubmit();
    };
    tick();
    const interval = setInterval(tick, 1000);
    return () => clearInterval(interval);
  }, [phase, attempt]);

  const startAttempt = async () => {
    try {
      setError('');
      const res = await client.post(`/courses/${slug}/assessment/start/`);
      setAttempt(res.data);
      setAnswers({});
      setCurrentIndex(0);
      setPhase('active');
    } catch (err: any) {
      setError(err.response?.data?.error || 'Failed to start assessment');
    }
  };

  const selectAnswer = (questionId: number, optionIndex: number, multiSelect: boolean) => {
    setAnswers(prev => {
      if (multiSelect) {
        const current = (prev[questionId] as number[]) || [];
        const updated = current.includes(optionIndex)
          ? current.filter(i => i !== optionIndex)
          : [...current, optionIndex];
        return { ...prev, [questionId]: updated };
      }
      return { ...prev, [questionId]: optionIndex };
    });
  };

  const handleSubmit = useCallback(async () => {
    if (!attempt || submitting) return;
    setSubmitting(true);
    try {
      const res = await client.post(`/courses/${slug}/assessment/submit/`, {
        attempt_id: attempt.attempt_id,
        answers,
      });
      setResult(res.data);
      setPhase('results');
    } catch (err: any) {
      setError(err.response?.data?.error || 'Submission failed');
    } finally {
      setSubmitting(false);
    }
  }, [attempt, answers, slug, submitting]);

  const formatTime = (seconds: number) => {
    const m = Math.floor(seconds / 60);
    const s = seconds % 60;
    return `${m}:${s.toString().padStart(2, '0')}`;
  };

  if (phase === 'loading') {
    return (
      <div className="flex items-center justify-center min-h-[60vh]">
        <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-primary" />
      </div>
    );
  }

  // Info/start screen
  if (phase === 'info') {
    return (
      <div className="container max-w-2xl mx-auto py-8 px-4" dir={isRTL ? 'rtl' : 'ltr'}>
        <Button variant="ghost" onClick={() => navigate(slug ? `/courses/${slug}` : '/my-learning')} className="mb-4">
          <ArrowLeft className="w-4 h-4 mr-2" />
          {isRTL ? 'عودة' : 'Back'}
        </Button>

        {error && !info && (
          <Card className="mb-4 border-destructive">
            <CardContent className="pt-6 text-center">
              <AlertTriangle className="w-12 h-12 text-destructive mx-auto mb-3" />
              <h3 className="font-semibold text-lg mb-2">{isRTL ? 'خطأ في تحميل الاختبار' : 'Assessment Not Available'}</h3>
              <p className="text-destructive mb-4">{error}</p>
              <div className="flex gap-2 justify-center">
                <Button onClick={() => navigate('/my-learning')}>
                  {isRTL ? 'العودة إلى تعلمي' : 'Back to My Learning'}
                </Button>
                {slug && (
                  <Button variant="outline" onClick={() => navigate(`/courses/${slug}`)}>
                    {isRTL ? 'عرض الدورة' : 'View Course'}
                  </Button>
                )}
              </div>
            </CardContent>
          </Card>
        )}

        {error && info && (
          <Card className="mb-4 border-destructive">
            <CardContent className="pt-4">
              <p className="text-destructive flex items-center gap-2">
                <AlertTriangle className="w-4 h-4" /> {error}
              </p>
            </CardContent>
          </Card>
        )}

        {info && (
          <Card>
            <CardHeader>
              <CardTitle className="text-2xl">{info.title}</CardTitle>
              {info.description && <p className="text-muted-foreground">{info.description}</p>}
            </CardHeader>
            <CardContent className="space-y-4">
              <div className="grid grid-cols-2 gap-4 text-sm">
                <div className="flex items-center gap-2">
                  <Trophy className="w-4 h-4 text-yellow-500" />
                  <span>{isRTL ? 'درجة النجاح' : 'Passing Score'}: {info.passing_score}%</span>
                </div>
                <div className="flex items-center gap-2">
                  <Clock className="w-4 h-4 text-blue-500" />
                  <span>
                    {info.time_limit_minutes > 0
                      ? `${info.time_limit_minutes} ${isRTL ? 'دقيقة' : 'min'}`
                      : isRTL ? 'بدون حد زمني' : 'No time limit'}
                  </span>
                </div>
                <div>
                  {isRTL ? 'عدد الأسئلة' : 'Questions'}: {info.question_count}
                </div>
                <div>
                  {isRTL ? 'المحاولات' : 'Attempts'}: {info.attempts_used}/{info.max_attempts || '∞'}
                </div>
              </div>

              {info.has_passed && (
                <div className="p-3 bg-green-50 dark:bg-green-950 rounded-lg flex items-center gap-2">
                  <CheckCircle2 className="w-5 h-5 text-green-600" />
                  <span className="text-green-700 dark:text-green-300 font-medium">
                    {isRTL ? 'لقد اجتزت هذا الاختبار!' : "You've passed this assessment!"}
                    {info.best_score && ` (${info.best_score.toFixed(0)}%)`}
                  </span>
                </div>
              )}

              {!info.has_passed && info.best_score && (
                <div className="p-3 bg-yellow-50 dark:bg-yellow-950 rounded-lg">
                  <span className="text-yellow-700 dark:text-yellow-300">
                    {isRTL ? 'أفضل نتيجة' : 'Best score'}: {info.best_score.toFixed(0)}%
                  </span>
                </div>
              )}

              <Button
                onClick={startAttempt}
                disabled={info.has_passed || (info.attempts_remaining !== null && info.attempts_remaining <= 0)}
                className="w-full"
                size="lg"
              >
                {info.has_passed
                  ? (isRTL ? 'تم الاجتياز' : 'Already Passed')
                  : info.attempts_used > 0
                    ? (isRTL ? 'إعادة المحاولة' : 'Retry Assessment')
                    : (isRTL ? 'ابدأ الاختبار' : 'Start Assessment')}
              </Button>
            </CardContent>
          </Card>
        )}
      </div>
    );
  }

  // Active assessment
  if (phase === 'active' && attempt) {
    const questions = attempt.questions;
    const current = questions[currentIndex];
    const isMultiSelect = current?.question_type === 'multi_select';
    const answeredCount = Object.keys(answers).length;

    return (
      <div className="container max-w-3xl mx-auto py-6 px-4" dir={isRTL ? 'rtl' : 'ltr'}>
        {/* Header */}
        <div className="flex items-center justify-between mb-4">
          <span className="text-sm text-muted-foreground">
            {isRTL ? 'السؤال' : 'Question'} {currentIndex + 1}/{questions.length}
          </span>
          {timeLeft !== null && (
            <Badge variant={timeLeft < 60 ? 'destructive' : 'secondary'} className="text-sm">
              <Clock className="w-3 h-3 mr-1" />
              {formatTime(timeLeft)}
            </Badge>
          )}
        </div>

        <Progress value={(answeredCount / questions.length) * 100} className="mb-6" />

        {/* Question */}
        <Card className="mb-6">
          <CardHeader>
            <div className="flex items-center gap-2 mb-2">
              <Badge variant="outline">{current.difficulty}</Badge>
              {current.points > 1 && <Badge variant="secondary">{current.points} pts</Badge>}
              {isMultiSelect && (
                <Badge variant="outline" className="text-xs">
                  {isRTL ? 'اختر عدة إجابات' : 'Select multiple'}
                </Badge>
              )}
            </div>
            <CardTitle className="text-lg leading-relaxed">{current.question}</CardTitle>
          </CardHeader>
          <CardContent className="space-y-3">
            {current.options.map((opt) => {
              const selected = isMultiSelect
                ? ((answers[current.id] as number[]) || []).includes(opt.index)
                : answers[current.id] === opt.index;

              return (
                <button
                  key={opt.index}
                  onClick={() => selectAnswer(current.id, opt.index, isMultiSelect)}
                  className={`w-full text-${isRTL ? 'right' : 'left'} p-4 rounded-lg border-2 transition-all ${
                    selected
                      ? 'border-primary bg-primary/5 ring-1 ring-primary'
                      : 'border-border hover:border-primary/50'
                  }`}
                >
                  {opt.text}
                </button>
              );
            })}
          </CardContent>
        </Card>

        {/* Navigation */}
        <div className="flex items-center justify-between">
          <Button
            variant="outline"
            onClick={() => setCurrentIndex(i => Math.max(0, i - 1))}
            disabled={currentIndex === 0}
          >
            {isRTL ? 'السابق' : 'Previous'}
          </Button>

          <div className="flex gap-1 flex-wrap justify-center max-w-[200px]">
            {questions.map((q, i) => (
              <button
                key={q.id}
                onClick={() => setCurrentIndex(i)}
                className={`w-6 h-6 rounded text-xs ${
                  i === currentIndex
                    ? 'bg-primary text-primary-foreground'
                    : answers[q.id] !== undefined
                      ? 'bg-primary/20 text-primary'
                      : 'bg-muted text-muted-foreground'
                }`}
              >
                {i + 1}
              </button>
            ))}
          </div>

          {currentIndex < questions.length - 1 ? (
            <Button onClick={() => setCurrentIndex(i => i + 1)}>
              {isRTL ? 'التالي' : 'Next'}
            </Button>
          ) : (
            <Button
              onClick={handleSubmit}
              disabled={submitting || answeredCount === 0}
              variant="default"
            >
              {submitting
                ? (isRTL ? 'جارٍ الإرسال...' : 'Submitting...')
                : (isRTL ? 'إرسال الإجابات' : 'Submit')}
            </Button>
          )}
        </div>

        {answeredCount < questions.length && currentIndex === questions.length - 1 && (
          <p className="text-center text-sm text-muted-foreground mt-3">
            {isRTL
              ? `${questions.length - answeredCount} سؤال بدون إجابة`
              : `${questions.length - answeredCount} unanswered question(s)`}
          </p>
        )}
      </div>
    );
  }

  // Results screen
  if (phase === 'results' && result) {
    return (
      <div className="container max-w-2xl mx-auto py-8 px-4" dir={isRTL ? 'rtl' : 'ltr'}>
        <Card className={`mb-6 ${result.passed ? 'border-green-500' : 'border-red-500'}`}>
          <CardHeader className="text-center">
            {result.passed ? (
              <Trophy className="w-16 h-16 mx-auto text-yellow-500 mb-2" />
            ) : (
              <XCircle className="w-16 h-16 mx-auto text-red-500 mb-2" />
            )}
            <CardTitle className="text-2xl">
              {result.passed
                ? (isRTL ? 'مبروك! لقد نجحت' : 'Congratulations! You Passed!')
                : (isRTL ? 'لم تنجح هذه المرة' : "You Didn't Pass This Time")}
            </CardTitle>
          </CardHeader>
          <CardContent>
            <div className="text-center mb-6">
              <div className="text-5xl font-bold mb-1">
                {result.score.toFixed(0)}%
              </div>
              <p className="text-muted-foreground">
                {result.correct_answers}/{result.total_questions} {isRTL ? 'إجابة صحيحة' : 'correct'}
              </p>
              <p className="text-sm text-muted-foreground mt-1">
                {isRTL ? 'درجة النجاح' : 'Passing'}: {result.passing_score}%
              </p>
            </div>

            <div className="grid grid-cols-2 gap-4 text-sm mb-6">
              <div className="p-3 bg-muted rounded-lg text-center">
                <div className="font-medium">{formatTime(result.time_spent_seconds)}</div>
                <div className="text-muted-foreground">{isRTL ? 'الوقت المستغرق' : 'Time Spent'}</div>
              </div>
              <div className="p-3 bg-muted rounded-lg text-center">
                <div className="font-medium">
                  {result.attempts_remaining !== null ? result.attempts_remaining : '∞'}
                </div>
                <div className="text-muted-foreground">{isRTL ? 'محاولات متبقية' : 'Attempts Left'}</div>
              </div>
            </div>

            {/* Per-question results */}
            {result.results.length > 0 && (
              <div className="space-y-2 mt-4">
                <h3 className="font-medium mb-2">{isRTL ? 'تفاصيل الإجابات' : 'Answer Details'}</h3>
                {result.results.map((r, i) => (
                  <div key={r.question_id} className={`p-3 rounded-lg border ${r.is_correct ? 'bg-green-50 dark:bg-green-950 border-green-200' : 'bg-red-50 dark:bg-red-950 border-red-200'}`}>
                    <div className="flex items-center gap-2">
                      {r.is_correct
                        ? <CheckCircle2 className="w-4 h-4 text-green-600" />
                        : <XCircle className="w-4 h-4 text-red-600" />}
                      <span className="text-sm font-medium">
                        {isRTL ? `السؤال ${i + 1}` : `Question ${i + 1}`}
                      </span>
                    </div>
                    {r.explanation && (
                      <p className="text-xs text-muted-foreground mt-1 ml-6">{r.explanation}</p>
                    )}
                  </div>
                ))}
              </div>
            )}

            <div className="flex gap-3 mt-6">
              {!result.passed && result.attempts_remaining !== 0 && (
                <Button onClick={startAttempt} className="flex-1">
                  {isRTL ? 'إعادة المحاولة' : 'Try Again'}
                </Button>
              )}
              <Button
                variant="outline"
                onClick={() => navigate(`/course/${slug}`)}
                className="flex-1"
              >
                {isRTL ? 'العودة للدورة' : 'Back to Course'}
              </Button>
            </div>
          </CardContent>
        </Card>
      </div>
    );
  }

  return null;
}
