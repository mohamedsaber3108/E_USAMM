import { useState, useEffect, useCallback } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import { useTranslation } from 'react-i18next';
import { useLocation, useNavigate } from 'react-router-dom';
import { X, ArrowRight } from 'lucide-react';
import { useAuth } from '@/contexts/AuthContext';
import { MasarCharacter, MasarCharacterMini, type MasarExpression } from './MasarCharacter';
import { MasarCharacterFull, MasarExpression as FullExpression, MasarPose } from './MasarCharacterFull';

// ─── Types ──────────────────────────────────────────────────────────────────

interface CharacterEvent {
  type: 'course_completed' | 'lesson_completed' | 'achievement_earned' | 'streak_milestone' | 'level_up' | 'certificate_earned';
  data?: any;
}

interface FAQScenario {
  id: string;
  message: string;
  message_ar: string;
  expression: MasarExpression;
  buttons: Array<{
    label: string;
    label_ar: string;
    response: string;
    response_ar: string;
  }>;
}

interface ContextualNudge {
  id: string;
  message: string;
  message_ar: string;
  expression: MasarExpression;
  cta?: { label: string; label_ar: string; route: string };
  autoDismiss?: number;
}

// ─── Data ───────────────────────────────────────────────────────────────────

const LANDING_SCENARIOS: FAQScenario[] = [
  {
    id: 'welcome',
    message: "Hi! I'm Masar — your learning companion at E-USAM.",
    message_ar: 'مرحباً! أنا مسار — رفيقك في رحلة التعلم في E-USAM.',
    expression: 'waving',
    buttons: [
      {
        label: 'What is E-USAM?',
        label_ar: 'ما هو E-USAM؟',
        response: 'E-USAM is a gamified learning platform powered by AI. Learn through interactive cards, earn XP, unlock achievements, and get personalized learning paths!',
        response_ar: 'E-USAM منصة تعليمية تفاعلية مدعومة بالذكاء الاصطناعي. تعلم من خلال البطاقات التفاعلية، واكسب نقاط الخبرة، وافتح الإنجازات!',
      },
      {
        label: 'How does learning work?',
        label_ar: 'كيف يعمل التعلم؟',
        response: 'Choose a course, complete interactive lessons, earn points and badges, track your progress, and level up! I create personalized roadmaps just for you.',
        response_ar: 'اختر دورة، أكمل الدروس التفاعلية، اكسب النقاط والشارات، تتبع تقدمك، وارتقِ بمستواك! أنشئ لك خرائط طريق مخصصة.',
      },
      {
        label: 'Why choose E-USAM?',
        label_ar: 'لماذا E-USAM؟',
        response: 'AI-powered coaching, gamified learning with XP & streaks, verified certificates, personalized career roadmaps, and a supportive learning community.',
        response_ar: 'تدريب بالذكاء الاصطناعي، تعلم تفاعلي بنقاط الخبرة، شهادات موثقة، خرائط طريق مهنية مخصصة، ومجتمع تعليمي داعم.',
      },
    ],
  },
  {
    id: 'features',
    message: 'Discover what makes E-USAM special!',
    message_ar: 'اكتشف ما يجعل E-USAM مميزاً!',
    expression: 'excited',
    buttons: [
      {
        label: 'Gamification',
        label_ar: 'نظام التلعيب',
        response: 'Earn XP, level up, unlock achievements, maintain learning streaks, compete on leaderboards, and collect badges as you learn!',
        response_ar: 'اكسب نقاط الخبرة، ارتقِ بمستواك، افتح الإنجازات، حافظ على سلاسل التعلم، وتنافس على لوحات المتصدرين!',
      },
      {
        label: 'AI Learning Coach',
        label_ar: 'المدرب الذكي',
        response: "I'm Masar — your personal AI learning coach! I create custom roadmaps, smart recommendations, and learning paths tailored to your goals.",
        response_ar: 'أنا مسار — مدربك التعليمي الذكي! أنشئ خرائط طريق مخصصة وتوصيات ذكية مصممة لأهدافك.',
      },
      {
        label: 'Certificates',
        label_ar: 'الشهادات',
        response: 'Earn verified certificates when you complete courses! Share them on LinkedIn and showcase your achievements.',
        response_ar: 'احصل على شهادات موثقة عند إكمال الدورات! شاركها على LinkedIn واعرض إنجازاتك.',
      },
    ],
  },
  {
    id: 'getting_started',
    message: 'Ready to begin your learning journey?',
    message_ar: 'هل أنت مستعد لبدء رحلة التعلم؟',
    expression: 'happy',
    buttons: [
      {
        label: 'Is it free?',
        label_ar: 'هل هو مجاني؟',
        response: "Yes! We offer many free courses. Premium courses unlock advanced features, but there's plenty to learn for free!",
        response_ar: 'نعم! نقدم العديد من الدورات المجانية. الدورات المميزة تفتح ميزات متقدمة، لكن هناك الكثير للتعلم مجاناً!',
      },
      {
        label: 'How to start?',
        label_ar: 'كيف أبدأ؟',
        response: 'Sign up, browse courses, enroll in what interests you, and start learning! Or talk to me for a personalized roadmap.',
        response_ar: 'سجل، تصفح الدورات، سجل فيما يهمك، وابدأ التعلم! أو تحدث معي للحصول على خريطة طريق مخصصة.',
      },
      {
        label: 'Learning paths?',
        label_ar: 'مسارات التعلم؟',
        response: 'We have curated career paths — from Programming to Marketing to AI. Each path guides you through courses in the right order with milestones along the way.',
        response_ar: 'لدينا مسارات مهنية منسقة — من البرمجة إلى التسويق إلى الذكاء الاصطناعي. كل مسار يرشدك خلال الدورات بالترتيب الصحيح.',
      },
    ],
  },
];

const DISMISSED_KEY = 'masar_companion_dismissed';

// ─── Component ──────────────────────────────────────────────────────────────

export default function MasarCompanion() {
  const { t, i18n } = useTranslation();
  const { isAuthenticated, user } = useAuth();
  const location = useLocation();
  const navigate = useNavigate();
  const isAr = i18n.language === 'ar';

  const [mode, setMode] = useState<'minimized' | 'faq' | 'nudge' | 'celebration'>('minimized');
  const [expression, setExpression] = useState<MasarExpression>('idle');
  const [currentScenario, setCurrentScenario] = useState(0);
  const [selectedResponse, setSelectedResponse] = useState<string | null>(null);
  const [showConfetti, setShowConfetti] = useState(false);
  const [celebrationMessage, setCelebrationMessage] = useState('');
  const [nudge, setNudge] = useState<ContextualNudge | null>(null);

  // Dismissed tracking
  const wasDismissed = useCallback((id: string): boolean => {
    try {
      const dismissed = JSON.parse(localStorage.getItem(DISMISSED_KEY) || '{}');
      const time = dismissed[id];
      if (!time) return false;
      return Date.now() - time < 60 * 60 * 1000;
    } catch { return false; }
  }, []);

  const markDismissed = useCallback((id: string) => {
    try {
      const dismissed = JSON.parse(localStorage.getItem(DISMISSED_KEY) || '{}');
      dismissed[id] = Date.now();
      localStorage.setItem(DISMISSED_KEY, JSON.stringify(dismissed));
    } catch {}
  }, []);

  // ─── Landing page FAQ mode ──────────────────────────────────────────────
  useEffect(() => {
    if (!isAuthenticated && location.pathname === '/') {
      const timer = setTimeout(() => {
        if (!wasDismissed('landing_faq')) {
          setMode('faq');
          setExpression('waving');
        }
      }, 3000);
      return () => clearTimeout(timer);
    }
  }, [isAuthenticated, location.pathname, wasDismissed]);

  // ─── Celebration events ─────────────────────────────────────────────────
  useEffect(() => {
    if (!isAuthenticated) return;

    const handleEvent = (e: CustomEvent<CharacterEvent>) => {
      const { type, data } = e.detail;

      const messages: Record<string, { en: string; ar: string; expr: MasarExpression }> = {
        course_completed: {
          en: `Congratulations! You completed "${data?.title}"! 🎓`,
          ar: `تهانينا! أكملت "${data?.title}"! 🎓`,
          expr: 'celebrating',
        },
        lesson_completed: {
          en: 'Great work! Keep the momentum going! 💪',
          ar: 'عمل رائع! حافظ على الزخم! 💪',
          expr: 'happy',
        },
        achievement_earned: {
          en: `Achievement unlocked: ${data?.name}! 🏆`,
          ar: `إنجاز جديد: ${data?.name}! 🏆`,
          expr: 'celebrating',
        },
        streak_milestone: {
          en: `Amazing! ${data?.days} day learning streak! 🔥`,
          ar: `رائع! ${data?.days} يوم متتالي من التعلم! 🔥`,
          expr: 'excited',
        },
        level_up: {
          en: `Level Up! You're now Level ${data?.level}! ⚡`,
          ar: `ارتقيت! أنت الآن في المستوى ${data?.level}! ⚡`,
          expr: 'celebrating',
        },
        certificate_earned: {
          en: 'Certificate earned! Share your achievement! 📜',
          ar: 'حصلت على شهادة! شارك إنجازك! 📜',
          expr: 'celebrating',
        },
      };

      const msg = messages[type];
      if (msg && !wasDismissed(type)) {
        setCelebrationMessage(isAr ? msg.ar : msg.en);
        setExpression(msg.expr);
        setMode('celebration');
        if (msg.expr === 'celebrating') {
          setShowConfetti(true);
          setTimeout(() => setShowConfetti(false), 3500);
        }
        setTimeout(() => {
          setMode('minimized');
          setExpression('idle');
        }, 6000);
      }
    };

    window.addEventListener('platform:character' as any, handleEvent);
    return () => window.removeEventListener('platform:character' as any, handleEvent);
  }, [isAuthenticated, isAr, wasDismissed]);

  // ─── Contextual nudges (logged-in users) ────────────────────────────────
  useEffect(() => {
    if (!isAuthenticated || mode !== 'minimized') return;

    const nudges: Array<ContextualNudge & { route: string | RegExp; delay: number }> = [
      {
        id: 'dashboard_welcome',
        route: '/dashboard',
        message: 'Welcome back! Ready to continue learning?',
        message_ar: 'مرحباً بعودتك! هل أنت مستعد لمتابعة التعلم؟',
        expression: 'happy',
        cta: { label: 'My Learning', label_ar: 'تعلمي', route: '/my-learning' },
        delay: 4000,
        autoDismiss: 8000,
      },
      {
        id: 'courses_help',
        route: '/courses',
        message: 'Need help choosing? I can build a personalized roadmap for you!',
        message_ar: 'تحتاج مساعدة في الاختيار؟ يمكنني بناء خريطة طريق مخصصة لك!',
        expression: 'thinking',
        cta: { label: 'Talk to Masar', label_ar: 'تحدث مع مسار', route: '/ai-coach' },
        delay: 20000,
        autoDismiss: 10000,
      },
    ];

    const currentPath = location.pathname;
    const match = nudges.find(n => {
      const routeMatch = typeof n.route === 'string' ? currentPath === n.route : n.route.test(currentPath);
      return routeMatch && !wasDismissed(n.id);
    });

    if (match) {
      const timer = setTimeout(() => {
        setNudge(match);
        setExpression(match.expression);
        setMode('nudge');
        if (match.autoDismiss) {
          setTimeout(() => {
            setMode('minimized');
            setExpression('idle');
            setNudge(null);
          }, match.autoDismiss);
        }
      }, match.delay);
      return () => clearTimeout(timer);
    }
  }, [isAuthenticated, location.pathname, wasDismissed, mode]);

  // ─── Dismiss helpers ────────────────────────────────────────────────────
  const dismiss = () => {
    if (mode === 'faq') markDismissed('landing_faq');
    if (mode === 'nudge' && nudge) markDismissed(nudge.id);
    setMode('minimized');
    setExpression('idle');
    setSelectedResponse(null);
    setNudge(null);
  };

  // Hide on AI Coach page and course player (full-screen experiences)
  if (location.pathname === '/ai-coach' || location.pathname.startsWith('/player/')) return null;

  // ─── Render ─────────────────────────────────────────────────────────────
  const scenario = LANDING_SCENARIOS[currentScenario];

  return (
    <>
      {/* Confetti */}
      {showConfetti && (
        <div className="fixed inset-0 pointer-events-none z-[100]">
          {[...Array(30)].map((_, i) => (
            <motion.div
              key={i}
              className="absolute w-2 h-2 rounded-full"
              style={{
                background: ['#0d9488', '#10b981', '#f59e0b', '#8b5cf6', '#06b6d4', '#ec4899'][i % 6],
                left: `${Math.random() * 100}%`,
                top: '-10px',
              }}
              animate={{
                y: window.innerHeight + 100,
                rotate: Math.random() * 720,
                opacity: [1, 1, 0],
              }}
              transition={{
                duration: 2.5 + Math.random() * 2,
                delay: Math.random() * 0.6,
                ease: 'easeOut',
              }}
            />
          ))}
        </div>
      )}

      {/* Minimized floating character button - FULL CHARACTER */}
      <AnimatePresence>
        {mode === 'minimized' && (
          <motion.button
            initial={{ scale: 0, opacity: 0, y: 20 }}
            animate={{ scale: 1, opacity: 1, y: 0 }}
            exit={{ scale: 0, opacity: 0, y: 20 }}
            whileHover={{ scale: 1.05, y: -5 }}
            whileTap={{ scale: 0.95 }}
            onClick={() => {
              if (isAuthenticated) {
                navigate('/ai-coach');
              } else {
                setMode('faq');
                setExpression('waving');
              }
            }}
            className="fixed bottom-6 end-6 z-50 cursor-pointer group"
            aria-label="Masar"
            style={{ width: '100px', height: '100px' }}
          >
            {/* Ambient glow */}
            <motion.div
              className="absolute -inset-4 rounded-full bg-gradient-to-br from-teal-400/30 to-cyan-400/30 blur-xl"
              animate={{
                scale: [1, 1.2, 1],
                opacity: [0.3, 0.5, 0.3]
              }}
              transition={{ duration: 3, repeat: Infinity, ease: 'easeInOut' }}
            />

            {/* Full Character */}
            <motion.div
              className="relative"
              animate={{ y: [0, -8, 0] }}
              transition={{ duration: 2.5, repeat: Infinity, ease: 'easeInOut' }}
            >
              <MasarCharacterFull
                size={100}
                expression={expression as FullExpression}
                pose="waving"
                animated={true}
              />
            </motion.div>

            {/* Status indicator */}
            <motion.div
              className="absolute top-0 end-0 w-4 h-4 bg-green-400 rounded-full border-2 border-white dark:border-gray-900 shadow-lg"
              animate={{ scale: [1, 1.2, 1] }}
              transition={{ duration: 2, repeat: Infinity }}
            />

            {/* Tooltip on hover */}
            <motion.div
              className="absolute bottom-full mb-3 end-0 px-3 py-2 bg-gray-900 dark:bg-gray-800 text-white text-sm font-medium rounded-xl shadow-xl opacity-0 group-hover:opacity-100 transition-opacity whitespace-nowrap pointer-events-none"
              initial={{ y: 10 }}
              whileHover={{ y: 0 }}
            >
              <div className="flex items-center gap-2">
                <span className="text-lg">👋</span>
                <span>
                  {isAuthenticated
                    ? (isAr ? 'تحدث مع مسار' : 'Talk to Masar')
                    : (isAr ? 'مرحباً! اسألني' : 'Hi! Ask me anything')}
                </span>
              </div>
              {/* Tooltip arrow */}
              <div className="absolute top-full end-4 -mt-1 w-3 h-3 bg-gray-900 dark:bg-gray-800 transform rotate-45" />
            </motion.div>
          </motion.button>
        )}
      </AnimatePresence>

      {/* FAQ panel (landing page — unauthenticated users) */}
      <AnimatePresence>
        {mode === 'faq' && (
          <motion.div
            initial={{ opacity: 0, y: 30, scale: 0.92 }}
            animate={{ opacity: 1, y: 0, scale: 1 }}
            exit={{ opacity: 0, y: 30, scale: 0.92 }}
            transition={{ type: 'spring', stiffness: 320, damping: 26 }}
            className="fixed bottom-6 end-6 z-50 w-[320px] max-w-[calc(100vw-3rem)]"
            dir={isAr ? 'rtl' : 'ltr'}
          >
            <div className="bg-white dark:bg-gray-800 rounded-2xl shadow-2xl shadow-teal-900/10 border border-teal-100 dark:border-teal-900/50 overflow-hidden">
              {/* Header */}
              <div className="bg-gradient-to-r from-teal-600 to-teal-700 px-4 py-3 flex items-center gap-3">
                <div className="w-16 h-16 flex items-center justify-center">
                  <MasarCharacterFull size={60} expression={expression as FullExpression} pose="waving" animated={true} />
                </div>
                <div className="flex-1 min-w-0">
                  <p className="text-white text-sm font-bold">{isAr ? 'مسار' : 'Masar'}</p>
                  <p className="text-teal-100 text-[10px]">{isAr ? 'رفيقك في التعلم' : 'Your learning companion'}</p>
                </div>
                <button onClick={dismiss} className="text-white/60 hover:text-white transition-colors p-1">
                  <X className="w-4 h-4" />
                </button>
              </div>

              {/* Content */}
              <div className="p-4">
                <p className="text-sm text-gray-800 dark:text-gray-200 font-medium mb-3 leading-relaxed">
                  {isAr ? scenario.message_ar : scenario.message}
                </p>

                {selectedResponse ? (
                  <motion.div
                    initial={{ opacity: 0, y: -5 }}
                    animate={{ opacity: 1, y: 0 }}
                    className="bg-teal-50 dark:bg-teal-900/20 rounded-xl p-3 mb-3"
                  >
                    <p className="text-xs text-gray-700 dark:text-gray-300 leading-relaxed">
                      {selectedResponse}
                    </p>
                    <button
                      onClick={() => setSelectedResponse(null)}
                      className="text-[10px] text-teal-600 dark:text-teal-400 mt-2 font-medium hover:underline"
                    >
                      {isAr ? '← أسئلة أخرى' : '← More questions'}
                    </button>
                  </motion.div>
                ) : (
                  <div className="space-y-2">
                    {scenario.buttons.map((btn, i) => (
                      <button
                        key={i}
                        onClick={() => {
                          setSelectedResponse(isAr ? btn.response_ar : btn.response);
                          setExpression('happy');
                        }}
                        className="w-full text-start text-xs font-medium text-teal-700 dark:text-teal-300 bg-teal-50 dark:bg-teal-900/20 hover:bg-teal-100 dark:hover:bg-teal-900/40 rounded-lg px-3 py-2.5 transition-colors"
                      >
                        {isAr ? btn.label_ar : btn.label}
                      </button>
                    ))}
                  </div>
                )}
              </div>

              {/* Scenario navigation */}
              <div className="px-4 pb-3 flex items-center justify-between border-t border-gray-100 dark:border-gray-700 pt-3">
                <button
                  onClick={() => { setCurrentScenario((currentScenario - 1 + LANDING_SCENARIOS.length) % LANDING_SCENARIOS.length); setSelectedResponse(null); }}
                  className="text-[11px] text-teal-600 dark:text-teal-400 hover:text-teal-800 transition-colors font-medium"
                >
                  {isAr ? 'التالي' : 'Previous'}
                </button>
                <div className="flex gap-1.5">
                  {LANDING_SCENARIOS.map((_, i) => (
                    <button
                      key={i}
                      onClick={() => { setCurrentScenario(i); setSelectedResponse(null); }}
                      className={`w-2 h-2 rounded-full transition-all ${i === currentScenario ? 'bg-teal-600 scale-125' : 'bg-gray-200 dark:bg-gray-600 hover:bg-gray-300'}`}
                    />
                  ))}
                </div>
                <button
                  onClick={() => { setCurrentScenario((currentScenario + 1) % LANDING_SCENARIOS.length); setSelectedResponse(null); }}
                  className="text-[11px] text-teal-600 dark:text-teal-400 hover:text-teal-800 transition-colors font-medium"
                >
                  {isAr ? 'السابق' : 'Next'}
                </button>
              </div>
            </div>
          </motion.div>
        )}
      </AnimatePresence>

      {/* Celebration toast - FULL CHARACTER */}
      <AnimatePresence>
        {mode === 'celebration' && (
          <motion.div
            initial={{ opacity: 0, y: 40, scale: 0.9 }}
            animate={{ opacity: 1, y: 0, scale: 1 }}
            exit={{ opacity: 0, y: 40, scale: 0.9 }}
            transition={{ type: 'spring', stiffness: 280, damping: 22 }}
            className="fixed bottom-6 end-6 z-50 w-[380px] max-w-[calc(100vw-3rem)]"
            dir={isAr ? 'rtl' : 'ltr'}
          >
            <div className="bg-gradient-to-br from-white to-teal-50 dark:from-gray-800 dark:to-gray-900 rounded-2xl shadow-2xl shadow-teal-900/20 border-2 border-teal-200 dark:border-teal-900/50 p-4 flex items-center gap-4 relative overflow-hidden">
              {/* Celebration background effects */}
              <motion.div
                className="absolute inset-0 bg-gradient-to-br from-teal-400/10 to-cyan-400/10"
                animate={{ opacity: [0.3, 0.6, 0.3] }}
                transition={{ duration: 1.5, repeat: Infinity }}
              />

              <div className="relative z-10 flex-shrink-0">
                <MasarCharacterFull
                  size={80}
                  expression="celebrating"
                  pose="celebrating"
                  animated={true}
                />
              </div>

              <div className="flex-1 pt-1 min-w-0 relative z-10">
                <p className="text-base font-bold text-gray-900 dark:text-white leading-relaxed mb-1">
                  {celebrationMessage}
                </p>
                <p className="text-xs text-teal-600 dark:text-teal-400">
                  {isAr ? 'أحسنت! استمر في التقدم 🎉' : 'Great job! Keep it up! 🎉'}
                </p>
              </div>

              <button
                onClick={() => { setMode('minimized'); setExpression('idle'); }}
                className="text-gray-400 hover:text-gray-600 p-1 relative z-10"
              >
                <X className="w-4 h-4" />
              </button>
            </div>
          </motion.div>
        )}
      </AnimatePresence>

      {/* Contextual nudge - FULL CHARACTER */}
      <AnimatePresence>
        {mode === 'nudge' && nudge && (
          <motion.div
            initial={{ opacity: 0, y: 20, scale: 0.95 }}
            animate={{ opacity: 1, y: 0, scale: 1 }}
            exit={{ opacity: 0, y: 20, scale: 0.95 }}
            transition={{ type: 'spring', stiffness: 300, damping: 24 }}
            className="fixed bottom-6 end-6 z-50 w-[340px] max-w-[calc(100vw-3rem)]"
            dir={isAr ? 'rtl' : 'ltr'}
          >
            <div className="bg-white dark:bg-gray-800 rounded-2xl shadow-2xl shadow-teal-900/10 border border-teal-100 dark:border-teal-900/50 p-4 flex items-center gap-3">
              <div className="flex-shrink-0">
                <MasarCharacterFull
                  size={70}
                  expression={expression as FullExpression}
                  pose="pointing"
                  animated={true}
                />
              </div>
              <div className="flex-1 pt-0.5 min-w-0">
                <p className="text-sm text-gray-800 dark:text-gray-200 leading-relaxed mb-2">
                  {isAr ? nudge.message_ar : nudge.message}
                </p>
                {nudge.cta && (
                  <button
                    onClick={() => { dismiss(); navigate(nudge.cta!.route); }}
                    className="inline-flex items-center gap-1 px-3 py-1.5 text-xs font-semibold text-white bg-teal-600 hover:bg-teal-700 rounded-lg transition-colors"
                  >
                    {isAr ? nudge.cta.label_ar : nudge.cta.label}
                    <ArrowRight className="w-3 h-3 rtl:rotate-180" />
                  </button>
                )}
              </div>
              <button onClick={dismiss} className="text-gray-400 hover:text-gray-600 p-0.5 self-start">
                <X className="w-4 h-4" />
              </button>
            </div>
          </motion.div>
        )}
      </AnimatePresence>
    </>
  );
}

// ─── Trigger functions (backwards compatibility) ────────────────────────────

export const triggerCourseCompleted = (title: string) => {
  window.dispatchEvent(new CustomEvent('platform:character', {
    detail: { type: 'course_completed', data: { title } }
  }));
};

export const triggerLessonCompleted = () => {
  window.dispatchEvent(new CustomEvent('platform:character', {
    detail: { type: 'lesson_completed' }
  }));
};

export const triggerAchievementEarned = (name: string) => {
  window.dispatchEvent(new CustomEvent('platform:character', {
    detail: { type: 'achievement_earned', data: { name } }
  }));
};

export const triggerStreakMilestone = (days: number) => {
  window.dispatchEvent(new CustomEvent('platform:character', {
    detail: { type: 'streak_milestone', data: { days } }
  }));
};

export const triggerLevelUp = (level: number) => {
  window.dispatchEvent(new CustomEvent('platform:character', {
    detail: { type: 'level_up', data: { level } }
  }));
};

export const triggerCertificateEarned = () => {
  window.dispatchEvent(new CustomEvent('platform:character', {
    detail: { type: 'certificate_earned' }
  }));
};

export function notifyCardCompleted() {
  if (typeof window !== 'undefined') {
    window.dispatchEvent(new CustomEvent('masar:cardCompleted'));
  }
}
