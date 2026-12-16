import { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { Button } from '@/components/ui/button';
import { useTranslation } from 'react-i18next';
import client from '@/api/client';
import SEO from '@/components/SEO';

interface QuizOption {
  value: string;
  label: string;
  label_ar: string;
}

interface QuizQuestion {
  id: string;
  question: string;
  question_ar: string;
  type: 'single_choice' | 'multi_choice' | 'text';
  options?: QuizOption[];
  placeholder?: string;
  placeholder_ar?: string;
}

interface PathPhase {
  phase: number;
  title: string;
  title_ar: string;
  courses: {
    course_id: number;
    title: string;
    slug: string;
    difficulty: string;
    duration_hours: number;
    category: string;
    thumbnail: string | null;
    reason: string;
    reason_ar: string;
  }[];
}

interface LearningPathData {
  id: number;
  title: string;
  title_ar: string;
  description: string;
  description_ar: string;
  goal_summary: string;
  goal_summary_ar: string;
  estimated_weeks: number;
  total_courses: number;
  total_hours: number;
  progress_percentage: number;
  is_accepted: boolean;
  phases: PathPhase[];
}

// SEO sits in a wrapper because the page returns from several steps.
export default function Onboarding() {
  const { t } = useTranslation();
  return (
    <>
      <SEO title={t('seo5.onboardingTitle')} />
      <OnboardingSteps />
    </>
  );
}

function OnboardingSteps() {
  const { i18n } = useTranslation();
  const navigate = useNavigate();
  const isAr = i18n.language?.startsWith('ar');

  const [step, setStep] = useState<'quiz' | 'loading' | 'result'>('quiz');
  const [questions, setQuestions] = useState<QuizQuestion[]>([]);
  const [currentQ, setCurrentQ] = useState(0);
  const [responses, setResponses] = useState<Record<string, any>>({});
  const [path, setPath] = useState<LearningPathData | null>(null);
  const [error, setError] = useState('');

  useEffect(() => {
    loadQuestions();
  }, []);

  const loadQuestions = async () => {
    try {
      const res = await client.get('/onboarding/questions/');
      setQuestions(res.data.questions);
      if (res.data.current_responses && Object.keys(res.data.current_responses).length > 0) {
        setResponses(res.data.current_responses);
      }
    } catch (err: any) {
      console.error('Failed to load onboarding questions:', err);
      setError(err.response?.data?.detail || 'Failed to load questions. Please refresh the page.');
    }
  };

  // Reload questions when domain is selected (adaptive)
  useEffect(() => {
    if (responses.domain_interest && currentQ >= 2) {
      // Refetch to get domain-specific questions
      client.get('/onboarding/questions/', { params: { domain: responses.domain_interest } })
        .then(res => {
          if (res.data.questions.length > questions.length) {
            setQuestions(res.data.questions);
          }
        })
        .catch(() => {});
    }
  }, [responses.domain_interest]);

  const handleAnswer = (questionId: string, value: any) => {
    setResponses(prev => ({ ...prev, [questionId]: value }));
  };

  const handleMultiAnswer = (questionId: string, value: string) => {
    setResponses(prev => {
      const current = prev[questionId] || [];
      if (current.includes(value)) {
        return { ...prev, [questionId]: current.filter((v: string) => v !== value) };
      }
      return { ...prev, [questionId]: [...current, value] };
    });
  };

  const handleNext = () => {
    if (currentQ < questions.length - 1) {
      setCurrentQ(prev => prev + 1);
    } else {
      submitQuiz();
    }
  };

  const handleBack = () => {
    if (currentQ > 0) setCurrentQ(prev => prev - 1);
  };

  const submitQuiz = async () => {
    setStep('loading');
    try {
      const res = await client.post('/onboarding/submit/', { responses });
      setPath(res.data.path);
      setStep('result');
    } catch (err: any) {
      setError(err.response?.data?.error || 'Failed to generate path');
      setStep('quiz');
    }
  };

  const acceptPath = async () => {
    try {
      await client.post('/onboarding/path/', { action: 'accept' });
      navigate('/my-learning');
    } catch {}
  };

  const regeneratePath = async () => {
    setStep('loading');
    try {
      const res = await client.post('/onboarding/path/', { action: 'regenerate', responses });
      setPath(res.data.path);
      setStep('result');
    } catch {
      setStep('result');
    }
  };

  // Quiz step
  if (step === 'quiz' && questions.length > 0) {
    const q = questions[currentQ];
    const progress = ((currentQ + 1) / questions.length) * 100;

    return (
      <div className="min-h-screen bg-gradient-to-br from-indigo-50 via-white to-purple-50 dark:from-gray-900 dark:via-gray-900 dark:to-gray-800 flex items-center justify-center p-4">
        <div className="w-full max-w-xl">
          {/* Progress bar */}
          <div className="mb-8">
            <div className="flex justify-between text-sm text-gray-500 dark:text-gray-400 mb-2">
              <span>{isAr ? `سؤال ${currentQ + 1} من ${questions.length}` : `Question ${currentQ + 1} of ${questions.length}`}</span>
              <span>{Math.round(progress)}%</span>
            </div>
            <div className="h-2 bg-gray-200 dark:bg-gray-700 rounded-full overflow-hidden">
              <div className="h-full bg-indigo-600 rounded-full transition-all duration-300" style={{ width: `${progress}%` }} />
            </div>
          </div>

          {/* Question card */}
          <div className="bg-white dark:bg-gray-800 rounded-2xl shadow-xl p-8">
            <h2 className="text-xl font-bold text-gray-900 dark:text-white mb-6" dir={isAr ? 'rtl' : 'ltr'}>
              {isAr ? q.question_ar : q.question}
            </h2>

            {/* Options */}
            {q.type === 'single_choice' && q.options && (
              <div className="space-y-3">
                {q.options.map(opt => (
                  <button
                    key={opt.value}
                    onClick={() => handleAnswer(q.id, opt.value)}
                    className={`w-full text-start p-4 rounded-xl border-2 transition-all ${
                      responses[q.id] === opt.value
                        ? 'border-indigo-500 bg-indigo-50 dark:bg-indigo-900/30'
                        : 'border-gray-200 dark:border-gray-600 hover:border-indigo-300'
                    }`}
                    dir={isAr ? 'rtl' : 'ltr'}
                  >
                    <span className="text-sm font-medium text-gray-800 dark:text-gray-200">
                      {isAr ? opt.label_ar : opt.label}
                    </span>
                  </button>
                ))}
              </div>
            )}

            {q.type === 'multi_choice' && q.options && (
              <div className="space-y-3">
                {q.options.map(opt => {
                  const selected = (responses[q.id] || []).includes(opt.value);
                  return (
                    <button
                      key={opt.value}
                      onClick={() => handleMultiAnswer(q.id, opt.value)}
                      className={`w-full text-start p-4 rounded-xl border-2 transition-all ${
                        selected
                          ? 'border-indigo-500 bg-indigo-50 dark:bg-indigo-900/30'
                          : 'border-gray-200 dark:border-gray-600 hover:border-indigo-300'
                      }`}
                      dir={isAr ? 'rtl' : 'ltr'}
                    >
                      <div className="flex items-center gap-3">
                        <div className={`w-5 h-5 rounded border-2 flex items-center justify-center ${selected ? 'bg-indigo-500 border-indigo-500' : 'border-gray-300'}`}>
                          {selected && <span className="text-white text-xs">✓</span>}
                        </div>
                        <span className="text-sm font-medium text-gray-800 dark:text-gray-200">
                          {isAr ? opt.label_ar : opt.label}
                        </span>
                      </div>
                    </button>
                  );
                })}
              </div>
            )}

            {q.type === 'text' && (
              <textarea
                className="w-full border-2 rounded-xl p-4 text-sm min-h-[100px] focus:outline-none focus:border-indigo-500 dark:bg-gray-700 dark:border-gray-600 dark:text-white"
                placeholder={isAr ? q.placeholder_ar : q.placeholder}
                value={responses[q.id] || ''}
                onChange={(e) => handleAnswer(q.id, e.target.value)}
                dir={isAr ? 'rtl' : 'ltr'}
              />
            )}

            {error && <p className="text-red-500 text-sm mt-3">{error}</p>}

            {/* Navigation */}
            <div className="flex justify-between mt-8">
              <Button variant="outline" onClick={handleBack} disabled={currentQ === 0}>
                {isAr ? '← السابق' : '← Back'}
              </Button>
              <Button
                onClick={handleNext}
                disabled={!responses[q.id] && q.type !== 'text'}
                className="bg-indigo-600 hover:bg-indigo-700 text-white"
              >
                {currentQ === questions.length - 1
                  ? (isAr ? 'إنشاء مسار التعلم 🚀' : 'Generate My Path 🚀')
                  : (isAr ? 'التالي →' : 'Next →')}
              </Button>
            </div>
          </div>

          {/* Skip option */}
          <div className="text-center mt-4">
            <button onClick={() => navigate('/courses')} className="text-sm text-gray-400 hover:text-gray-600">
              {isAr ? 'تخطي والتصفح' : 'Skip and browse courses'}
            </button>
          </div>
        </div>
      </div>
    );
  }

  // Loading step
  if (step === 'loading') {
    return (
      <div className="min-h-screen bg-gradient-to-br from-indigo-50 via-white to-purple-50 dark:from-gray-900 dark:via-gray-900 dark:to-gray-800 flex items-center justify-center">
        <div className="text-center">
          <div className="w-16 h-16 border-4 border-indigo-200 border-t-indigo-600 rounded-full animate-spin mx-auto mb-6" />
          <h2 className="text-xl font-bold text-gray-900 dark:text-white mb-2">
            {isAr ? 'نحلل إجاباتك...' : 'Analyzing your responses...'}
          </h2>
          <p className="text-gray-500 dark:text-gray-400">
            {isAr ? 'نبني مسار التعلم المخصص لك' : 'Building your personalized learning path'}
          </p>
        </div>
      </div>
    );
  }

  // Result step
  if (step === 'result' && path) {
    return (
      <div className="min-h-screen bg-gradient-to-br from-indigo-50 via-white to-purple-50 dark:from-gray-900 dark:via-gray-900 dark:to-gray-800 py-8 px-4">
        <div className="max-w-4xl mx-auto">
          {/* Header */}
          <div className="text-center mb-8">
            <span className="text-4xl mb-4 block">🎯</span>
            <h1 className="text-2xl font-bold text-gray-900 dark:text-white mb-2" dir={isAr ? 'rtl' : 'ltr'}>
              {isAr ? path.title_ar || path.title : path.title}
            </h1>
            <p className="text-gray-600 dark:text-gray-300 max-w-2xl mx-auto" dir={isAr ? 'rtl' : 'ltr'}>
              {isAr ? path.goal_summary_ar || path.goal_summary : path.goal_summary}
            </p>
            <div className="flex justify-center gap-6 mt-4 text-sm text-gray-500 dark:text-gray-400">
              <span>📚 {path.total_courses} {isAr ? 'دورة' : 'courses'}</span>
              <span>⏱ {path.estimated_weeks} {isAr ? 'أسبوع' : 'weeks'}</span>
              <span>🕐 {path.total_hours} {isAr ? 'ساعة' : 'hours'}</span>
            </div>
          </div>

          {/* Phases */}
          <div className="space-y-8">
            {path.phases.map((phase, pi) => (
              <div key={pi} className="relative">
                {/* Phase header */}
                <div className="flex items-center gap-3 mb-4">
                  <div className="w-10 h-10 rounded-full bg-indigo-600 text-white flex items-center justify-center font-bold">
                    {phase.phase}
                  </div>
                  <h3 className="text-lg font-bold text-gray-900 dark:text-white">
                    {isAr ? phase.title_ar || phase.title : phase.title}
                  </h3>
                </div>

                {/* Courses */}
                <div className="grid gap-4 ms-12">
                  {phase.courses.map((course, ci) => (
                    <div
                      key={ci}
                      className="bg-white dark:bg-gray-800 rounded-xl p-4 border border-gray-200 dark:border-gray-700 hover:shadow-md transition-shadow cursor-pointer"
                      onClick={() => navigate(`/courses/${course.slug}`)}
                    >
                      <div className="flex items-start gap-4">
                        <div className="flex-1">
                          <h4 className="font-semibold text-gray-900 dark:text-white">{course.title}</h4>
                          <div className="flex gap-3 mt-1 text-xs text-gray-500 dark:text-gray-400">
                            <span className={`px-2 py-0.5 rounded-full ${
                              course.difficulty === 'beginner' ? 'bg-green-100 text-green-700' :
                              course.difficulty === 'intermediate' ? 'bg-yellow-100 text-yellow-700' :
                              'bg-red-100 text-red-700'
                            }`}>
                              {course.difficulty}
                            </span>
                            <span>{course.duration_hours}h</span>
                            <span>{course.category}</span>
                          </div>
                          <p className="text-sm text-gray-600 dark:text-gray-300 mt-2" dir={isAr ? 'rtl' : 'ltr'}>
                            💡 {isAr ? course.reason_ar || course.reason : course.reason}
                          </p>
                        </div>
                      </div>
                    </div>
                  ))}
                </div>

                {/* Connector line */}
                {pi < path.phases.length - 1 && (
                  <div className="absolute start-5 top-14 bottom-0 w-0.5 bg-indigo-200 dark:bg-indigo-800" />
                )}
              </div>
            ))}
          </div>

          {/* Actions */}
          <div className="flex justify-center gap-4 mt-10">
            <Button
              onClick={acceptPath}
              className="bg-indigo-600 hover:bg-indigo-700 text-white px-8 py-3 text-lg"
            >
              {isAr ? '✅ قبول المسار والبدء' : '✅ Accept Path & Start Learning'}
            </Button>
            <Button variant="outline" onClick={regeneratePath}>
              {isAr ? '🔄 إعادة التوصية' : '🔄 Regenerate'}
            </Button>
          </div>
        </div>
      </div>
    );
  }

  // Error state
  if (error && questions.length === 0) {
    return (
      <div className="min-h-screen bg-gradient-to-br from-indigo-50 via-white to-purple-50 dark:from-gray-900 dark:via-gray-900 dark:to-gray-800 flex items-center justify-center p-4">
        <div className="max-w-md w-full bg-white dark:bg-gray-800 rounded-2xl shadow-xl p-8 text-center">
          <div className="w-16 h-16 bg-red-100 dark:bg-red-900/30 rounded-full flex items-center justify-center mx-auto mb-4">
            <span className="text-3xl">⚠️</span>
          </div>
          <h2 className="text-xl font-bold text-gray-900 dark:text-white mb-2">
            {isAr ? 'فشل تحميل الأسئلة' : 'Failed to Load Questions'}
          </h2>
          <p className="text-gray-600 dark:text-gray-300 mb-6">
            {error}
          </p>
          <div className="flex gap-3">
            <button
              onClick={() => { setError(''); loadQuestions(); }}
              className="flex-1 px-4 py-2 bg-indigo-600 hover:bg-indigo-700 text-white rounded-lg transition-colors"
            >
              {isAr ? 'إعادة المحاولة' : 'Try Again'}
            </button>
            <button
              onClick={() => navigate('/courses')}
              className="flex-1 px-4 py-2 bg-gray-200 hover:bg-gray-300 dark:bg-gray-700 dark:hover:bg-gray-600 text-gray-900 dark:text-white rounded-lg transition-colors"
            >
              {isAr ? 'تصفح الدورات' : 'Browse Courses'}
            </button>
          </div>
        </div>
      </div>
    );
  }

  // Fallback loading
  return (
    <div className="min-h-screen bg-gradient-to-br from-indigo-50 via-white to-purple-50 dark:from-gray-900 dark:via-gray-900 dark:to-gray-800 flex items-center justify-center">
      <div className="text-center">
        <div className="w-12 h-12 border-4 border-indigo-200 border-t-indigo-600 rounded-full animate-spin mx-auto mb-4" />
        <p className="text-gray-600 dark:text-gray-300">
          {isAr ? 'جاري التحميل...' : 'Loading...'}
        </p>
      </div>
    </div>
  );
}
