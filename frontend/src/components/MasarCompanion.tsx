import { useState, useEffect, useCallback } from 'react';
import { AnimatePresence } from 'framer-motion';
import { motion } from '@/lib/motion';
import { useTranslation } from 'react-i18next';
import { useLocation, useNavigate } from 'react-router-dom';
import { X, ArrowRight } from 'lucide-react';
import { useAuth } from '@/contexts/AuthContext';
import { MasarCharacter, MasarCharacterMini, type MasarExpression } from './MasarCharacter';
import { MasarCharacterFull, MasarExpression as FullExpression, MasarPose } from './MasarCharacterFull';
import { useSmartNudges } from '@/hooks/useSmartNudges';
import type { SmartNudge } from '@/api/learningAnalytics';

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

// Smart greeting based on time of day
function getTimeBasedGreeting(isAr: boolean): { message: string; expression: MasarExpression } {
  const hour = new Date().getHours();

  if (hour >= 5 && hour < 12) {
    return {
      message: isAr
        ? 'صباح الخير! قهوتك جاهزة؟ دعنا نبدأ يوماً مثمراً من التعلم ☕'
        : "Good morning! Coffee ready? Let's make today count ☕",
      expression: 'happy'
    };
  } else if (hour >= 12 && hour < 17) {
    return {
      message: isAr
        ? 'مساء الخير! وقت مثالي لتعلم شيء جديد 🌤️'
        : 'Good afternoon! Perfect time to learn something new 🌤️',
      expression: 'excited'
    };
  } else if (hour >= 17 && hour < 22) {
    return {
      message: isAr
        ? 'مساء الخير! هل أنت مستعد لجلسة تعلم مسائية مركزة؟ 🌆'
        : 'Good evening! Ready for a focused learning session? 🌆',
      expression: 'teaching'
    };
  } else {
    return {
      message: isAr
        ? 'تحرق زيت منتصف الليل؟ احترم عزيمتك! دعنا نجعلها تستحق 🌙'
        : "Burning the midnight oil? Respect the hustle! Let's make it count 🌙",
      expression: 'proud'
    };
  }
}

const LANDING_SCENARIOS: FAQScenario[] = [
  {
    id: 'welcome',
    message: "Hey! I'm Masar — your AI study partner. I've helped 10,000+ students land their dream tech jobs. Ready to level up your career?",
    message_ar: 'مرحباً! أنا مسار — شريكك الذكي في الدراسة. ساعدت أكثر من 10,000 طالب في الحصول على وظائف أحلامهم. مستعد لتطوير مسيرتك المهنية؟',
    expression: 'waving',
    buttons: [
      {
        label: 'What is E-USAM?',
        label_ar: 'ما هو E-USAM؟',
        response: "E-USAM is your shortcut to a tech career. AI-powered learning + gamification + real job skills = You landing that $90k+ dev job. Over 500 students already crushed their learning goals this month. Your turn? 🚀",
        response_ar: 'E-USAM هو طريقك السريع لمهنة تقنية. تعلم مدعوم بالذكاء الاصطناعي + تلعيب + مهارات عمل حقيقية = أنت تحصل على وظيفة بـ$90k+. أكثر من 500 طالب حققوا أهدافهم التعليمية هذا الشهر. دورك الآن؟ 🚀',
      },
      {
        label: 'How does learning work?',
        label_ar: 'كيف يعمل التعلم؟',
        response: "Simple: 1️⃣ Pick your dream job (Frontend Dev? Data Scientist? AI Engineer?) 2️⃣ I build you a personalized roadmap 3️⃣ Learn through hands-on projects 4️⃣ Earn verified certificates 5️⃣ Land the job. Average time to first offer: 4 months. Let's beat that record!",
        response_ar: 'بسيط: 1️⃣ اختر وظيفة أحلامك (Frontend Dev؟ Data Scientist؟ AI Engineer؟) 2️⃣ أبني لك خريطة طريق مخصصة 3️⃣ تعلم من خلال مشاريع عملية 4️⃣ احصل على شهادات موثقة 5️⃣ احصل على الوظيفة. متوسط الوقت للعرض الأول: 4 أشهر. دعنا نكسر هذا الرقم!',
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
        response: "I'm Masar — think of me as your AI study buddy who never sleeps 🧠 I track your learning patterns, suggest the best study times, identify your weak spots, prep you for exams, and connect you with study buddies. I've helped students cut study time by 40% while doubling retention. Ready to unlock your potential?",
        response_ar: 'أنا مسار — فكر بي كصديق دراستك الذكي الذي لا ينام أبداً 🧠 أتتبع أنماط تعلمك، أقترح أفضل أوقات الدراسة، أحدد نقاط ضعفك، أجهزك للامتحانات، وأربطك بزملاء الدراسة. ساعدت الطلاب على تقليل وقت الدراسة بنسبة 40% مع مضاعفة الاستيعاب. مستعد لإطلاق إمكاناتك؟',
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

  // Smart Nudges from Backend
  const { nudges: backendNudges, dismiss: dismissBackendNudge, actionTaken, isLoading: nudgesLoading } = useSmartNudges();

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
    } catch (error) {
      console.error('Failed to mark nudge as dismissed:', error);
    }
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
          en: `Well done — you've completed "${data?.title}"! 🎓 You've built a solid, practical skill. Ready to choose what to learn next?`,
          ar: `أحسنت — أكملت "${data?.title}"! 🎓 لقد بنيت مهارة عملية متينة. مستعد لاختيار ما ستتعلمه تالياً؟`,
          expr: 'celebrating',
        },
        lesson_completed: {
          en: 'Nicely done. 💪 That took focus, and you saw it through. Keep this steady rhythm — real understanding is built one step at a time.',
          ar: 'عمل رائع. 💪 تطلّب ذلك تركيزاً، وقد أتممته. حافظ على هذا الإيقاع الثابت — الفهم الحقيقي يُبنى خطوة بخطوة.',
          expr: 'proud',
        },
        achievement_earned: {
          en: `Achievement unlocked: ${data?.name}! 🏆 A meaningful milestone in your learning journey. Keep going.`,
          ar: `إنجاز جديد: ${data?.name}! 🏆 محطة مهمة في رحلتك التعليمية. واصل تقدّمك.`,
          expr: 'celebrating',
        },
        streak_milestone: {
          en: `🔥 ${data?.days}-day streak! Consistency is the strongest learning habit there is. A little every day adds up to a lot.`,
          ar: `🔥 ${data?.days} يوماً متتالياً! الاستمرارية هي أقوى عادة في التعلّم. القليل كل يوم يتراكم إلى الكثير.`,
          expr: 'excited',
        },
        level_up: {
          en: `⚡ Level ${data?.level} reached! Your progress reflects real, growing mastery. Onward to the next challenge.`,
          ar: `⚡ وصلت إلى المستوى ${data?.level}! تقدّمك يعكس إتقاناً حقيقياً يتنامى. إلى التحدي التالي.`,
          expr: 'celebrating',
        },
        certificate_earned: {
          en: '📜 Certificate earned — a verified record of what you now know. Something to be genuinely proud of.',
          ar: '📜 حصلت على شهادة — سجلّ موثّق لما تُتقنه الآن. إنجاز يستحق الفخر حقاً.',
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

    const timeGreeting = getTimeBasedGreeting(isAr);

    const nudges: Array<ContextualNudge & { route: string | RegExp; delay: number }> = [
      {
        id: 'dashboard_welcome',
        route: '/dashboard',
        message: `${timeGreeting.message} Shall we pick up where you left off?`,
        message_ar: `${timeGreeting.message} هل نكمل من حيث توقفت؟`,
        expression: timeGreeting.expression,
        cta: { label: 'Continue Learning', label_ar: 'متابعة التعلم', route: '/my-learning' },
        delay: 3000,
        autoDismiss: 8000,
      },
      {
        id: 'courses_overwhelmed',
        route: '/courses',
        message: 'Lots of courses to choose from — that can feel like a lot. Would you like me to suggest a learning path that fits your goals?',
        message_ar: 'هناك الكثير من الدورات للاختيار منها — قد يبدو ذلك كثيراً. هل تريد أن أقترح مساراً تعليمياً يناسب أهدافك؟',
        expression: 'empathetic',
        cta: { label: 'Suggest a Path', label_ar: 'اقترح مساراً', route: '/ai-coach' },
        delay: 15000,
        autoDismiss: 10000,
      },
      {
        id: 'my_learning_motivation',
        route: '/my-learning',
        message: 'Steady, consistent study is what turns effort into real skill. Every session here moves you forward.',
        message_ar: 'الدراسة المنتظمة والثابتة هي ما يحوّل الجهد إلى مهارة حقيقية. كل جلسة هنا تدفعك خطوة للأمام.',
        expression: 'encouraging',
        delay: 5000,
        autoDismiss: 10000,
      },
      {
        id: 'careers_decision',
        route: '/careers',
        message: 'Choosing a direction is a great first step. Tell me what interests you, and I can help map out a path to get there.',
        message_ar: 'اختيار الوجهة خطوة أولى ممتازة. أخبرني بما يثير اهتمامك، ويمكنني مساعدتك في رسم مسار للوصول إليه.',
        expression: 'thinking',
        cta: { label: 'Explore Paths', label_ar: 'استكشف المسارات', route: '/ai-coach' },
        delay: 8000,
        autoDismiss: 12000,
      },
      {
        id: 'profile_incomplete',
        route: '/profile',
        message: 'A complete profile helps me tailor recommendations to you. Adding your goals and interests makes the guidance sharper.',
        message_ar: 'الملف الشخصي المكتمل يساعدني على تخصيص التوصيات لك. إضافة أهدافك واهتماماتك تجعل الإرشاد أدق.',
        expression: 'pointing',
        delay: 5000,
        autoDismiss: 10000,
      },
      {
        id: 'leaderboard_competition',
        route: '/leaderboard',
        message: "You're making great progress! A little more focused study will move you up. Want to find your next course?",
        message_ar: 'أنت تحرز تقدماً رائعاً! المزيد من الدراسة المركّزة سيرفع ترتيبك. هل تريد أن نجد دورتك التالية؟',
        expression: 'excited',
        cta: { label: 'Find a Course', label_ar: 'ابحث عن دورة', route: '/courses' },
        delay: 4000,
        autoDismiss: 10000,
      },
      {
        id: 'badges_collector',
        route: '/badges',
        message: 'Badges mark real milestones in your learning. The consistency badges are especially rewarding — they reflect a genuine study habit.',
        message_ar: 'الشارات تُوثّق محطات حقيقية في تعلّمك. شارات الاستمرارية مجزية بشكل خاص — فهي تعكس عادة دراسية أصيلة.',
        expression: 'proud',
        delay: 3000,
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

  // ─── Backend Smart Nudges (Priority over local nudges) ─────────────────
  useEffect(() => {
    if (!isAuthenticated || mode !== 'minimized' || !backendNudges.length) return;

    // Get highest priority backend nudge
    const topNudge = backendNudges[0];

    // Show backend nudge after 3 seconds
    const timer = setTimeout(() => {
      // Convert backend nudge to display format
      const displayNudge: ContextualNudge = {
        id: `backend_${topNudge.id}`,
        message: isAr ? topNudge.message_ar : topNudge.message,
        message_ar: topNudge.message_ar,
        expression: topNudge.expression as MasarExpression,
        cta: topNudge.cta_url ? {
          label: topNudge.cta_label,
          label_ar: topNudge.cta_label_ar,
          route: topNudge.cta_url
        } : undefined,
        autoDismiss: 15000 // 15 seconds
      };

      setNudge(displayNudge);
      setExpression(topNudge.expression as MasarExpression);
      setMode('nudge');

      // Auto dismiss
      setTimeout(() => {
        dismissBackendNudge(topNudge.id);
        setMode('minimized');
        setExpression('idle');
        setNudge(null);
      }, 15000);
    }, 3000);

    return () => clearTimeout(timer);
  }, [backendNudges, isAuthenticated, mode, isAr, dismissBackendNudge]);

  // ─── Dismiss helpers ────────────────────────────────────────────────────
  const dismiss = () => {
    if (mode === 'faq') markDismissed('landing_faq');
    if (mode === 'nudge' && nudge) {
      // Check if it's a backend nudge
      if (nudge.id.startsWith('backend_')) {
        const backendId = parseInt(nudge.id.replace('backend_', ''));
        dismissBackendNudge(backendId);
      } else {
        markDismissed(nudge.id);
      }
    }
    setMode('minimized');
    setExpression('idle');
    setSelectedResponse(null);
    setNudge(null);
  };

  // Handle CTA click for backend nudges
  const handleNudgeCTA = (route: string) => {
    if (nudge && nudge.id.startsWith('backend_')) {
      const backendId = parseInt(nudge.id.replace('backend_', ''));
      actionTaken(backendId);
    }
    navigate(route);
    dismiss();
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
            aria-label={t('wt12.masarName')}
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

            {/* Tooltip on hover — width-capped so it never clips off-screen */}
            <motion.div
              className="absolute bottom-full mb-3 end-0 w-max max-w-[min(16rem,calc(100vw-2rem))] px-3 py-2 bg-gray-900 dark:bg-gray-800 text-white text-sm font-medium rounded-xl shadow-xl opacity-0 group-hover:opacity-100 transition-opacity pointer-events-none"
              initial={{ y: 10 }}
              whileHover={{ y: 0 }}
            >
              <div className="flex items-center gap-2">
                <span className="text-lg shrink-0">👋</span>
                <span className="leading-snug">
                  {isAuthenticated
                    ? (isAr ? 'تحدث مع مسار' : 'Talk to Masar')
                    : (isAr ? 'مرحباً! اسألني أي شيء' : 'Hi! Ask me anything')}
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
                <button onClick={dismiss} aria-label={t('wt12.masarClose')} className="text-white/60 hover:text-white transition-colors p-1">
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
                      aria-label={`${t('wt12.masarTopic')} ${i + 1}`}
                      aria-current={i === currentScenario ? 'step' : undefined}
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
                aria-label={t('wt12.masarClose')}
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
                    onClick={() => handleNudgeCTA(nudge.cta!.route)}
                    className="inline-flex items-center gap-1 px-3 py-1.5 text-xs font-semibold text-white bg-teal-600 hover:bg-teal-700 rounded-lg transition-colors"
                  >
                    {isAr ? nudge.cta.label_ar : nudge.cta.label}
                    <ArrowRight className="w-3 h-3 rtl:rotate-180" />
                  </button>
                )}
              </div>
              <button onClick={dismiss} aria-label={t('wt12.masarClose')} className="text-gray-400 hover:text-gray-600 p-0.5 self-start">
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
