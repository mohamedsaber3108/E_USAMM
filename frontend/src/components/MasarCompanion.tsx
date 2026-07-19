import { useState, useEffect, useCallback, useRef } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import { useTranslation } from 'react-i18next';
import { useLocation, useNavigate } from 'react-router-dom';
import { X, Send, ChevronDown, ArrowRight } from 'lucide-react';
import { useAuth } from '@/contexts/AuthContext';
import { MasarCharacter, MasarCharacterMini, type MasarExpression } from './MasarCharacter';
import client from '@/api/client';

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

interface MiniChatMessage {
  role: 'user' | 'assistant';
  content: string;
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
    message: 'Welcome to E-USAM! I\'m Masar, your learning companion.',
    message_ar: 'مرحباً بك في E-USAM! أنا مسار، رفيقك في رحلة التعلم.',
    expression: 'waving',
    buttons: [
      {
        label: 'What is E-USAM?',
        label_ar: 'ما هو E-USAM؟',
        response: 'E-USAM is a gamified learning platform powered by AI. Learn through interactive cards, earn XP, unlock achievements, and get personalized learning paths!',
        response_ar: 'E-USAM منصة تعليمية تفاعلية مدعومة بالذكاء الاصطناعي. تعلم من خلال البطاقات التفاعلية، واكسب نقاط الخبرة، وافتح الإنجازات!',
      },
      {
        label: 'How does it work?',
        label_ar: 'كيف يعمل؟',
        response: 'Choose a course, complete interactive lessons, earn points and badges, track your progress, and level up! I create personalized roadmaps just for you.',
        response_ar: 'اختر دورة، أكمل الدروس التفاعلية، اكسب النقاط والشارات، تتبع تقدمك، وارتقِ بمستواك! أنشئ لك خرائط طريق مخصصة.',
      },
      {
        label: 'What can I learn?',
        label_ar: 'ماذا يمكنني أن أتعلم؟',
        response: 'Programming, Web Development, Data Science, AI, Digital Marketing, Business, Design, and more! Explore our categories to find your passion.',
        response_ar: 'البرمجة، تطوير الويب، علوم البيانات، الذكاء الاصطناعي، التسويق الرقمي، الأعمال، التصميم، وأكثر! استكشف فئاتنا للعثور على شغفك.',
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
        label: 'AI Coach',
        label_ar: 'المدرب الذكي',
        response: 'I\'m Masar — your personal AI learning coach! I create custom roadmaps, smart recommendations, and learning paths tailored to your goals.',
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
        response: 'Yes! We offer many free courses. Premium courses unlock advanced features, but there\'s plenty to learn for free!',
        response_ar: 'نعم! نقدم العديد من الدورات المجانية. الدورات المميزة تفتح ميزات متقدمة، لكن هناك الكثير للتعلم مجاناً!',
      },
      {
        label: 'How to start?',
        label_ar: 'كيف أبدأ؟',
        response: 'Sign up, browse courses, enroll in what interests you, and start learning! Or chat with me for a personalized roadmap.',
        response_ar: 'سجل، تصفح الدورات، سجل فيما يهمك، وابدأ التعلم! أو تحدث معي للحصول على خريطة طريق مخصصة.',
      },
      {
        label: 'Need help?',
        label_ar: 'تحتاج مساعدة؟',
        response: 'Check our FAQ page, contact support, or chat with me anytime! I\'m here to help you succeed.',
        response_ar: 'راجع صفحة الأسئلة الشائعة، اتصل بالدعم، أو تحدث معي في أي وقت! أنا هنا لمساعدتك على النجاح.',
      },
    ],
  },
];

const DISMISSED_KEY = 'masar_companion_dismissed';
const CHAT_HISTORY_KEY = 'masar_mini_chat';

// ─── Component ──────────────────────────────────────────────────────────────

export default function MasarCompanion() {
  const { t, i18n } = useTranslation();
  const { isAuthenticated, user } = useAuth();
  const location = useLocation();
  const navigate = useNavigate();
  const isAr = i18n.language === 'ar';

  // State
  const [mode, setMode] = useState<'minimized' | 'faq' | 'nudge' | 'chat' | 'celebration'>('minimized');
  const [expression, setExpression] = useState<MasarExpression>('idle');
  const [currentScenario, setCurrentScenario] = useState(0);
  const [selectedResponse, setSelectedResponse] = useState<string | null>(null);
  const [showConfetti, setShowConfetti] = useState(false);
  const [celebrationMessage, setCelebrationMessage] = useState('');
  const [nudge, setNudge] = useState<ContextualNudge | null>(null);

  // Chat state
  const [chatMessages, setChatMessages] = useState<MiniChatMessage[]>([]);
  const [chatInput, setChatInput] = useState('');
  const [isChatLoading, setIsChatLoading] = useState(false);
  const chatScrollRef = useRef<HTMLDivElement>(null);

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
          en: `Congratulations! You completed "${data?.title}"!`,
          ar: `تهانينا! أكملت "${data?.title}"!`,
          expr: 'celebrating',
        },
        lesson_completed: {
          en: 'Great work! Keep the momentum going!',
          ar: 'عمل رائع! حافظ على الزخم!',
          expr: 'happy',
        },
        achievement_earned: {
          en: `Achievement unlocked: ${data?.name}!`,
          ar: `إنجاز جديد: ${data?.name}!`,
          expr: 'celebrating',
        },
        streak_milestone: {
          en: `Amazing! ${data?.days} day learning streak!`,
          ar: `رائع! ${data?.days} يوم متتالي من التعلم!`,
          expr: 'excited',
        },
        level_up: {
          en: `Level Up! You're now Level ${data?.level}!`,
          ar: `ارتقيت! أنت الآن في المستوى ${data?.level}!`,
          expr: 'celebrating',
        },
        certificate_earned: {
          en: 'Certificate earned! Share your achievement!',
          ar: 'حصلت على شهادة! شارك إنجازك!',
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
          setTimeout(() => setShowConfetti(false), 3000);
        }
        setTimeout(() => {
          if (mode === 'celebration') {
            setMode('minimized');
            setExpression('idle');
          }
        }, 6000);
      }
    };

    window.addEventListener('platform:character' as any, handleEvent);
    return () => window.removeEventListener('platform:character' as any, handleEvent);
  }, [isAuthenticated, isAr, wasDismissed, mode]);

  // ─── Contextual nudges ──────────────────────────────────────────────────
  useEffect(() => {
    if (!isAuthenticated || mode !== 'minimized') return;

    const nudges: Array<ContextualNudge & { route: string | RegExp; condition?: () => boolean; delay: number }> = [
      {
        id: 'dashboard_welcome',
        route: '/dashboard',
        message: 'Welcome back! Ready to continue learning?',
        message_ar: 'مرحباً بعودتك! هل أنت مستعد لمتابعة التعلم؟',
        expression: 'happy',
        cta: { label: 'My Learning', label_ar: 'تعلمي', route: '/my-learning' },
        delay: 3000,
      },
      {
        id: 'courses_browse',
        route: '/courses',
        message: 'Need help finding the right course? I can help!',
        message_ar: 'تحتاج مساعدة في اختيار الدورة المناسبة؟ يمكنني المساعدة!',
        expression: 'thinking',
        cta: { label: 'Ask Me', label_ar: 'اسألني', route: '/ai-coach' },
        delay: 15000,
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

  // ─── Chat functions ─────────────────────────────────────────────────────
  const openChat = () => {
    setMode('chat');
    setExpression('happy');
  };

  const sendMessage = useCallback(async () => {
    if (!chatInput.trim() || isChatLoading) return;
    const text = chatInput.trim();
    setChatInput('');
    setChatMessages(prev => [...prev, { role: 'user', content: text }]);
    setIsChatLoading(true);

    try {
      const res = await client.post('/ai-coach/chat/', {
        message: text,
        history: chatMessages.slice(-5),
        context: {},
      });

      let response = res.data.response;
      const autoEnrolled = res.data.auto_enrolled;
      const bundleCreated = res.data.bundle_created;

      if (bundleCreated && autoEnrolled?.length > 0) {
        const note = isAr
          ? `\n\n🎯 تم إنشاء مسار تعليمي!\n${autoEnrolled.map((c: any) => `• ${c.title}`).join('\n')}`
          : `\n\n🎯 Learning path created!\n${autoEnrolled.map((c: any) => `• ${c.title}`).join('\n')}`;
        response += note;
      } else if (autoEnrolled?.length > 0) {
        const names = autoEnrolled.map((c: any) => c.title).join(', ');
        response += isAr ? `\n\n✅ تم إضافة: ${names}` : `\n\n✅ Added: ${names}`;
      }

      setChatMessages(prev => [...prev, { role: 'assistant', content: response }]);
      setExpression('happy');
    } catch {
      setChatMessages(prev => [...prev, { role: 'assistant', content: isAr ? 'عذراً، حدث خطأ. حاول مرة أخرى.' : 'Sorry, an error occurred. Please try again.' }]);
      setExpression('thinking');
    } finally {
      setIsChatLoading(false);
    }
  }, [chatInput, chatMessages, isChatLoading, isAr]);

  useEffect(() => {
    if (chatScrollRef.current) {
      chatScrollRef.current.scrollTop = chatScrollRef.current.scrollHeight;
    }
  }, [chatMessages, isChatLoading]);

  // ─── Dismiss helpers ────────────────────────────────────────────────────
  const dismiss = () => {
    if (mode === 'faq') markDismissed('landing_faq');
    if (mode === 'nudge' && nudge) markDismissed(nudge.id);
    setMode('minimized');
    setExpression('idle');
    setSelectedResponse(null);
    setNudge(null);
  };

  // Hide on AI Coach full page
  if (location.pathname === '/ai-coach') return null;

  // ─── Render ─────────────────────────────────────────────────────────────
  const scenario = LANDING_SCENARIOS[currentScenario];

  return (
    <>
      {/* Confetti */}
      {showConfetti && (
        <div className="fixed inset-0 pointer-events-none z-[100]">
          {[...Array(25)].map((_, i) => (
            <motion.div
              key={i}
              className="absolute w-2 h-2 rounded-full"
              style={{
                background: ['#0d9488', '#10b981', '#f59e0b', '#8b5cf6', '#06b6d4'][i % 5],
                left: `${Math.random() * 100}%`,
                top: '-10px',
              }}
              animate={{
                y: window.innerHeight + 100,
                rotate: Math.random() * 720,
                opacity: [1, 1, 0],
              }}
              transition={{
                duration: 2 + Math.random() * 2,
                delay: Math.random() * 0.5,
                ease: 'easeOut',
              }}
            />
          ))}
        </div>
      )}

      {/* Minimized floating character */}
      <AnimatePresence>
        {mode === 'minimized' && (
          <motion.button
            initial={{ scale: 0 }}
            animate={{ scale: 1 }}
            exit={{ scale: 0 }}
            whileHover={{ scale: 1.1 }}
            whileTap={{ scale: 0.95 }}
            onClick={isAuthenticated ? openChat : () => { setMode('faq'); setExpression('waving'); }}
            className="fixed bottom-5 end-5 z-50 w-16 h-16 rounded-full bg-gradient-to-br from-teal-500 to-teal-700 shadow-xl shadow-teal-500/25 flex items-center justify-center cursor-pointer group"
            aria-label="Masar"
          >
            {/* Breathing glow */}
            <motion.div
              className="absolute inset-0 rounded-full bg-teal-400/30"
              animate={{ scale: [1, 1.3, 1], opacity: [0.4, 0.1, 0.4] }}
              transition={{ duration: 3, repeat: Infinity, ease: 'easeInOut' }}
            />
            <MasarCharacterMini size={36} expression={expression} />
            {/* Online dot */}
            <span className="absolute -top-0.5 -end-0.5 w-3.5 h-3.5 bg-green-400 rounded-full border-2 border-white dark:border-gray-900" />
          </motion.button>
        )}
      </AnimatePresence>

      {/* FAQ panel (landing page) */}
      <AnimatePresence>
        {mode === 'faq' && (
          <motion.div
            initial={{ opacity: 0, y: 30, scale: 0.9 }}
            animate={{ opacity: 1, y: 0, scale: 1 }}
            exit={{ opacity: 0, y: 30, scale: 0.9 }}
            transition={{ type: 'spring', stiffness: 300, damping: 25 }}
            className="fixed bottom-5 end-5 z-50 w-80 max-w-[calc(100vw-2.5rem)]"
            dir={isAr ? 'rtl' : 'ltr'}
          >
            <div className="bg-white dark:bg-gray-800 rounded-2xl shadow-2xl border border-teal-100 dark:border-teal-900/50 overflow-hidden">
              {/* Header with character */}
              <div className="bg-gradient-to-r from-teal-600 to-teal-700 px-4 py-3 flex items-center gap-3">
                <MasarCharacter size={40} expression={expression} />
                <div className="flex-1">
                  <p className="text-white text-sm font-semibold">{isAr ? 'مسار' : 'Masar'}</p>
                  <p className="text-teal-100 text-[10px]">{isAr ? 'رفيقك في التعلم' : 'Your learning companion'}</p>
                </div>
                <button onClick={dismiss} className="text-white/70 hover:text-white transition-colors">
                  <X className="w-4 h-4" />
                </button>
              </div>

              {/* Content */}
              <div className="p-4">
                <p className="text-sm text-gray-800 dark:text-gray-200 font-medium mb-3">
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
                      className="text-[10px] text-teal-600 dark:text-teal-400 mt-2 font-medium"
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
                  className="text-[11px] text-teal-600 dark:text-teal-400 hover:text-teal-800 transition-colors"
                >
                  {isAr ? 'التالي' : 'Previous'}
                </button>
                <div className="flex gap-1.5">
                  {LANDING_SCENARIOS.map((_, i) => (
                    <div key={i} className={`w-1.5 h-1.5 rounded-full transition-colors ${i === currentScenario ? 'bg-teal-600' : 'bg-gray-200 dark:bg-gray-600'}`} />
                  ))}
                </div>
                <button
                  onClick={() => { setCurrentScenario((currentScenario + 1) % LANDING_SCENARIOS.length); setSelectedResponse(null); }}
                  className="text-[11px] text-teal-600 dark:text-teal-400 hover:text-teal-800 transition-colors"
                >
                  {isAr ? 'السابق' : 'Next'}
                </button>
              </div>
            </div>
          </motion.div>
        )}
      </AnimatePresence>

      {/* Celebration toast */}
      <AnimatePresence>
        {mode === 'celebration' && (
          <motion.div
            initial={{ opacity: 0, y: 30, scale: 0.9 }}
            animate={{ opacity: 1, y: 0, scale: 1 }}
            exit={{ opacity: 0, y: 30, scale: 0.9 }}
            className="fixed bottom-5 end-5 z-50 max-w-xs"
            dir={isAr ? 'rtl' : 'ltr'}
          >
            <div className="bg-white dark:bg-gray-800 rounded-2xl shadow-2xl border border-teal-100 dark:border-teal-900/50 p-4 flex items-start gap-3">
              <MasarCharacter size={48} expression={expression} />
              <div className="flex-1 pt-1">
                <p className="text-sm font-medium text-gray-800 dark:text-gray-200">
                  {celebrationMessage}
                </p>
              </div>
              <button onClick={() => { setMode('minimized'); setExpression('idle'); }} className="text-gray-400 hover:text-gray-600">
                <X className="w-3.5 h-3.5" />
              </button>
            </div>
          </motion.div>
        )}
      </AnimatePresence>

      {/* Contextual nudge */}
      <AnimatePresence>
        {mode === 'nudge' && nudge && (
          <motion.div
            initial={{ opacity: 0, y: 20, scale: 0.95 }}
            animate={{ opacity: 1, y: 0, scale: 1 }}
            exit={{ opacity: 0, y: 20, scale: 0.95 }}
            className="fixed bottom-5 end-5 z-50 max-w-xs"
            dir={isAr ? 'rtl' : 'ltr'}
          >
            <div className="bg-white dark:bg-gray-800 rounded-2xl shadow-2xl border border-teal-100 dark:border-teal-900/50 p-4 flex items-start gap-3">
              <MasarCharacter size={44} expression={expression} />
              <div className="flex-1 pt-1">
                <p className="text-sm text-gray-800 dark:text-gray-200">
                  {isAr ? nudge.message_ar : nudge.message}
                </p>
                {nudge.cta && (
                  <button
                    onClick={() => { dismiss(); navigate(nudge.cta!.route); }}
                    className="mt-2 inline-flex items-center gap-1 text-xs font-medium text-teal-600 hover:text-teal-800 transition-colors"
                  >
                    {isAr ? nudge.cta.label_ar : nudge.cta.label}
                    <ArrowRight className="w-3 h-3 rtl:rotate-180" />
                  </button>
                )}
              </div>
              <button onClick={dismiss} className="text-gray-400 hover:text-gray-600">
                <X className="w-3.5 h-3.5" />
              </button>
            </div>
          </motion.div>
        )}
      </AnimatePresence>

      {/* Mini chat panel */}
      <AnimatePresence>
        {mode === 'chat' && (
          <motion.div
            initial={{ opacity: 0, y: 30, scale: 0.9 }}
            animate={{ opacity: 1, y: 0, scale: 1 }}
            exit={{ opacity: 0, y: 30, scale: 0.9 }}
            transition={{ type: 'spring', stiffness: 300, damping: 25 }}
            className="fixed bottom-5 end-5 z-50 w-80 h-[440px] bg-white dark:bg-gray-800 rounded-2xl shadow-2xl border border-teal-100 dark:border-teal-900/50 flex flex-col overflow-hidden"
            dir={isAr ? 'rtl' : 'ltr'}
          >
            {/* Header */}
            <div className="flex items-center justify-between px-4 py-3 bg-gradient-to-r from-teal-600 to-teal-700 text-white">
              <div className="flex items-center gap-2">
                <MasarCharacterMini size={24} />
                <div>
                  <p className="text-sm font-bold">{isAr ? 'مسار' : 'Masar'}</p>
                  <p className="text-[10px] text-teal-100">{isAr ? 'رفيقك في التعلم' : 'Your learning companion'}</p>
                </div>
              </div>
              <div className="flex items-center gap-1">
                <button
                  onClick={() => { setMode('minimized'); setExpression('idle'); }}
                  className="text-white/70 hover:text-white p-1 transition-colors"
                  title={isAr ? 'تصغير' : 'Minimize'}
                >
                  <ChevronDown className="w-4 h-4" />
                </button>
                <button
                  onClick={() => { navigate('/ai-coach'); setMode('minimized'); }}
                  className="text-[10px] text-teal-100 hover:text-white px-2 py-0.5 rounded border border-teal-400/30 hover:border-teal-300/60 transition-colors"
                >
                  {isAr ? 'محادثة كاملة' : 'Full Chat'}
                </button>
              </div>
            </div>

            {/* Messages */}
            <div ref={chatScrollRef} className="flex-1 overflow-y-auto p-3 space-y-2.5">
              {chatMessages.length === 0 && (
                <div className="text-center py-8">
                  <MasarCharacter size={56} expression="happy" className="mx-auto mb-3" />
                  <p className="text-xs text-gray-500 dark:text-gray-400">
                    {isAr ? 'مرحباً! كيف أقدر أساعدك اليوم؟' : 'Hi! How can I help you today?'}
                  </p>
                </div>
              )}
              {chatMessages.map((msg, i) => (
                <div key={i} className={`flex ${msg.role === 'user' ? 'justify-end' : 'justify-start'}`}>
                  <div className={`max-w-[80%] rounded-xl px-3 py-2 text-xs leading-relaxed ${
                    msg.role === 'user'
                      ? 'bg-teal-600 text-white rounded-br-sm'
                      : 'bg-gray-100 dark:bg-gray-700 text-gray-800 dark:text-gray-200 rounded-bl-sm'
                  }`}>
                    <p className="whitespace-pre-wrap">{msg.content}</p>
                  </div>
                </div>
              ))}
              {isChatLoading && (
                <div className="flex justify-start">
                  <div className="bg-gray-100 dark:bg-gray-700 rounded-xl px-3 py-2 flex gap-1">
                    <span className="w-1.5 h-1.5 bg-gray-400 rounded-full animate-bounce" style={{ animationDelay: '0ms' }} />
                    <span className="w-1.5 h-1.5 bg-gray-400 rounded-full animate-bounce" style={{ animationDelay: '150ms' }} />
                    <span className="w-1.5 h-1.5 bg-gray-400 rounded-full animate-bounce" style={{ animationDelay: '300ms' }} />
                  </div>
                </div>
              )}
            </div>

            {/* Input */}
            <div className="flex gap-2 p-3 border-t border-gray-100 dark:border-gray-700">
              <input
                type="text"
                value={chatInput}
                onChange={e => setChatInput(e.target.value)}
                onKeyDown={e => e.key === 'Enter' && !e.shiftKey && sendMessage()}
                placeholder={isAr ? 'اكتب رسالتك...' : 'Type a message...'}
                className="flex-1 border border-gray-200 dark:border-gray-600 rounded-lg px-3 py-2 text-xs focus:outline-none focus:ring-2 focus:ring-teal-500/50 dark:bg-gray-700 dark:text-white"
                disabled={isChatLoading}
              />
              <button
                onClick={sendMessage}
                disabled={!chatInput.trim() || isChatLoading}
                className="w-8 h-8 rounded-lg bg-teal-600 hover:bg-teal-700 disabled:opacity-40 text-white flex items-center justify-center transition-colors"
              >
                <Send className="w-3.5 h-3.5" />
              </button>
            </div>
          </motion.div>
        )}
      </AnimatePresence>
    </>
  );
}

// Re-export trigger functions for backwards compatibility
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
