import { useState, useEffect, useCallback } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import { useTranslation } from 'react-i18next';
import { X, Sparkles, Award, TrendingUp, Book, Zap, Target, Star } from 'lucide-react';
import { useAuth } from '@/contexts/AuthContext';
import { useLocation } from 'react-router-dom';

interface CharacterState {
  id: string;
  message: string;
  message_ar: string;
  icon: 'sparkles' | 'award' | 'trending' | 'book' | 'zap' | 'target' | 'star';
  animation: 'bounce' | 'celebrate' | 'wave' | 'point' | 'excited';
  showConfetti?: boolean;
  buttons?: Array<{
    label: string;
    label_ar: string;
    response: string;
    response_ar: string;
  }>;
}

const ICON_MAP = {
  sparkles: Sparkles,
  award: Award,
  trending: TrendingUp,
  book: Book,
  zap: Zap,
  target: Target,
  star: Star,
};

const ANIMATION_VARIANTS = {
  bounce: {
    y: [0, -15, 0],
    transition: { duration: 0.6, repeat: Infinity, repeatDelay: 2 }
  },
  celebrate: {
    rotate: [0, -10, 10, -10, 10, 0],
    scale: [1, 1.1, 1.1, 1.1, 1.1, 1],
    transition: { duration: 0.8, repeat: Infinity, repeatDelay: 3 }
  },
  wave: {
    rotate: [0, 15, 0, 15, 0],
    transition: { duration: 0.5, repeat: Infinity, repeatDelay: 2.5 }
  },
  point: {
    x: [0, 5, 0],
    y: [0, -3, 0],
    transition: { duration: 0.8, repeat: Infinity, repeatDelay: 1.5 }
  },
  excited: {
    scale: [1, 1.05, 1],
    y: [0, -5, 0],
    transition: { duration: 0.5, repeat: Infinity, repeatDelay: 1 }
  }
};

// Predefined scenarios for landing page (before login)
const LANDING_SCENARIOS: CharacterState[] = [
  {
    id: 'landing_welcome',
    message: 'Welcome to E-USAM! 👋 I\'m here to help you get started!',
    message_ar: 'مرحباً بك في E-USAM! 👋 أنا هنا لمساعدتك على البدء!',
    icon: 'sparkles',
    animation: 'wave',
    buttons: [
      {
        label: 'What is E-USAM?',
        label_ar: 'ما هو E-USAM؟',
        response: 'E-USAM is a gamified learning platform powered by AI. Learn through interactive cards, earn XP, unlock achievements, and get personalized learning paths from Masar AI!',
        response_ar: 'E-USAM منصة تعليمية تفاعلية مدعومة بالذكاء الاصطناعي. تعلم من خلال البطاقات التفاعلية، واكسب نقاط الخبرة، وافتح الإنجازات، واحصل على مسارات تعليمية مخصصة من مسار!'
      },
      {
        label: 'How does it work?',
        label_ar: 'كيف يعمل؟',
        response: 'Choose a course, complete interactive lessons, earn points and badges, track your progress, and level up! Our AI coach Masar creates personalized roadmaps just for you.',
        response_ar: 'اختر دورة، أكمل الدروس التفاعلية، اكسب النقاط والشارات، تتبع تقدمك، وارتقِ بمستواك! مدربنا الذكي مسار ينشئ خرائط طريق مخصصة لك فقط.'
      },
      {
        label: 'What can I learn?',
        label_ar: 'ماذا يمكنني أن أتعلم؟',
        response: 'Programming, Web Development, Data Science, AI & Machine Learning, Digital Marketing, Business, Design, and much more! Explore our categories to find your passion.',
        response_ar: 'البرمجة، تطوير الويب، علوم البيانات، الذكاء الاصطناعي والتعلم الآلي، التسويق الرقمي، الأعمال، التصميم، وأكثر من ذلك بكثير! استكشف فئاتنا للعثور على شغفك.'
      }
    ]
  },
  {
    id: 'landing_features',
    message: 'Discover what makes E-USAM special! ✨',
    message_ar: 'اكتشف ما يجعل E-USAM مميزاً! ✨',
    icon: 'star',
    animation: 'excited',
    buttons: [
      {
        label: 'Gamification System',
        label_ar: 'نظام التلعيب',
        response: 'Earn XP, level up, unlock achievements, maintain learning streaks, compete on leaderboards, and collect badges as you learn!',
        response_ar: 'اكسب نقاط الخبرة، ارتقِ بمستواك، افتح الإنجازات، حافظ على سلاسل التعلم، تنافس على لوحات المتصدرين، واجمع الشارات أثناء التعلم!'
      },
      {
        label: 'AI-Powered Coach',
        label_ar: 'المدرب الذكي',
        response: 'Meet Masar - your personal AI learning coach! Get custom roadmaps, smart course recommendations, and learning paths tailored to your goals and experience.',
        response_ar: 'تعرف على مسار - مدربك التعليمي الذكي! احصل على خرائط طريق مخصصة، وتوصيات دورات ذكية، ومسارات تعليمية مصممة خصيصاً لأهدافك وخبرتك.'
      },
      {
        label: 'Certificates',
        label_ar: 'الشهادات',
        response: 'Earn verified certificates when you complete courses! Share them on LinkedIn, add them to your resume, and showcase your achievements.',
        response_ar: 'احصل على شهادات موثقة عند إكمال الدورات! شاركها على LinkedIn، أضفها إلى سيرتك الذاتية، واعرض إنجازاتك.'
      }
    ]
  },
  {
    id: 'landing_getting_started',
    message: 'Ready to begin your learning journey? 🚀',
    message_ar: 'هل أنت مستعد لبدء رحلة التعلم الخاصة بك؟ 🚀',
    icon: 'target',
    animation: 'point',
    buttons: [
      {
        label: 'Is it free?',
        label_ar: 'هل هو مجاني؟',
        response: 'Yes! We offer many free courses to get you started. Premium courses unlock advanced features, but there\'s plenty to learn for free!',
        response_ar: 'نعم! نقدم العديد من الدورات المجانية للبدء. الدورات المميزة تفتح ميزات متقدمة، ولكن هناك الكثير للتعلم مجاناً!'
      },
      {
        label: 'How do I start?',
        label_ar: 'كيف أبدأ؟',
        response: 'Simply sign up, browse our course categories, enroll in courses that interest you, and start learning! Or chat with Masar AI for a personalized roadmap.',
        response_ar: 'ببساطة سجل، تصفح فئات دوراتنا، سجل في الدورات التي تهمك، وابدأ التعلم! أو تحدث مع مسار للحصول على خريطة طريق مخصصة.'
      },
      {
        label: 'Need help?',
        label_ar: 'تحتاج مساعدة؟',
        response: 'Check our FAQ page, contact support, or chat with Masar AI anytime! We\'re here to help you succeed in your learning journey.',
        response_ar: 'راجع صفحة الأسئلة الشائعة، اتصل بالدعم، أو تحدث مع مسار في أي وقت! نحن هنا لمساعدتك على النجاح في رحلة التعلم الخاصة بك.'
      }
    ]
  }
];

// Event-based scenarios for authenticated users
interface CharacterEvent {
  type: 'course_completed' | 'lesson_completed' | 'achievement_earned' | 'streak_milestone' | 'level_up' | 'certificate_earned';
  data?: any;
}

const DISMISSED_KEY = 'platform_character_dismissed';

export default function PlatformCharacter() {
  const { t, i18n } = useTranslation();
  const { isAuthenticated } = useAuth();
  const location = useLocation();
  const [isVisible, setIsVisible] = useState(false);
  const [currentState, setCurrentState] = useState<CharacterState | null>(null);
  const [selectedResponse, setSelectedResponse] = useState<string | null>(null);
  const [showConfetti, setShowConfetti] = useState(false);
  const [isHidden, setIsHidden] = useState(false);
  const [currentScenarioIndex, setCurrentScenarioIndex] = useState(0);

  const isAr = i18n.language === 'ar';

  // Check if character was dismissed recently
  const wasRecentlyDismissed = useCallback((id: string): boolean => {
    try {
      const dismissed = JSON.parse(localStorage.getItem(DISMISSED_KEY) || '{}');
      const dismissedTime = dismissed[id];
      if (!dismissedTime) return false;
      // Show again after 1 hour
      return Date.now() - dismissedTime < 60 * 60 * 1000;
    } catch {
      return false;
    }
  }, []);

  // Mark as dismissed
  const markDismissed = useCallback((id: string) => {
    try {
      const dismissed = JSON.parse(localStorage.getItem(DISMISSED_KEY) || '{}');
      dismissed[id] = Date.now();
      localStorage.setItem(DISMISSED_KEY, JSON.stringify(dismissed));
    } catch {
      // Ignore
    }
  }, []);

  // Handle landing page scenarios
  useEffect(() => {
    if (!isAuthenticated && location.pathname === '/') {
      // Show first landing scenario after 3 seconds
      const timer = setTimeout(() => {
        const scenario = LANDING_SCENARIOS[0];
        if (!wasRecentlyDismissed(scenario.id)) {
          setCurrentState(scenario);
          setCurrentScenarioIndex(0);
          setIsVisible(true);
        }
      }, 3000);

      return () => clearTimeout(timer);
    }
  }, [isAuthenticated, location.pathname, wasRecentlyDismissed]);

  // Listen for character events
  useEffect(() => {
    if (!isAuthenticated) return;

    const handleCharacterEvent = (e: CustomEvent<CharacterEvent>) => {
      const { type, data } = e.detail;

      const eventStates: Record<string, CharacterState> = {
        course_completed: {
          id: 'course_completed',
          message: `🎉 Congratulations! You completed "${data?.title}"!`,
          message_ar: `🎉 تهانينا! أكملت "${data?.title}"!`,
          icon: 'award',
          animation: 'celebrate',
          showConfetti: true,
        },
        lesson_completed: {
          id: 'lesson_completed',
          message: '✨ Great work! Keep up the momentum!',
          message_ar: '✨ عمل رائع! حافظ على الزخم!',
          icon: 'star',
          animation: 'excited',
        },
        achievement_earned: {
          id: 'achievement_earned',
          message: `🏆 New achievement unlocked: ${data?.name}!`,
          message_ar: `🏆 إنجاز جديد: ${data?.name}!`,
          icon: 'award',
          animation: 'celebrate',
          showConfetti: true,
        },
        streak_milestone: {
          id: 'streak_milestone',
          message: `🔥 Amazing! ${data?.days} day learning streak!`,
          message_ar: `🔥 رائع! ${data?.days} يوم متتالي من التعلم!`,
          icon: 'trending',
          animation: 'excited',
        },
        level_up: {
          id: 'level_up',
          message: `⚡ Level Up! You're now Level ${data?.level}!`,
          message_ar: `⚡ ارتقيت! أنت الآن في المستوى ${data?.level}!`,
          icon: 'zap',
          animation: 'celebrate',
          showConfetti: true,
        },
        certificate_earned: {
          id: 'certificate_earned',
          message: '🎓 Certificate earned! Share your achievement!',
          message_ar: '🎓 حصلت على شهادة! شارك إنجازك!',
          icon: 'award',
          animation: 'celebrate',
          showConfetti: true,
        }
      };

      const state = eventStates[type];
      if (state && !wasRecentlyDismissed(state.id)) {
        setCurrentState(state);
        setIsVisible(true);
        if (state.showConfetti) {
          setShowConfetti(true);
          setTimeout(() => setShowConfetti(false), 3000);
        }
      }
    };

    window.addEventListener('platform:character' as any, handleCharacterEvent);
    return () => window.removeEventListener('platform:character' as any, handleCharacterEvent);
  }, [isAuthenticated, wasRecentlyDismissed]);

  const handleMinimize = () => {
    // Just hide, don't dismiss forever
    setIsVisible(false);
    setSelectedResponse(null);
  };

  const handleButtonClick = (button: any) => {
    setSelectedResponse(isAr ? button.response_ar : button.response);
  };

  const handleToggleVisibility = () => {
    setIsHidden(!isHidden);
  };

  const handleNextScenario = () => {
    const nextIndex = (currentScenarioIndex + 1) % LANDING_SCENARIOS.length;
    setCurrentScenarioIndex(nextIndex);
    setCurrentState(LANDING_SCENARIOS[nextIndex]);
    setSelectedResponse(null);
  };

  const handlePrevScenario = () => {
    const prevIndex = (currentScenarioIndex - 1 + LANDING_SCENARIOS.length) % LANDING_SCENARIOS.length;
    setCurrentScenarioIndex(prevIndex);
    setCurrentState(LANDING_SCENARIOS[prevIndex]);
    setSelectedResponse(null);
  };

  if (!currentState || location.pathname === '/ai-coach') return null;

  const Icon = ICON_MAP[currentState.icon];
  const message = isAr ? currentState.message_ar : currentState.message;

  return (
    <>
      {/* Confetti effect */}
      {showConfetti && (
        <div className="fixed inset-0 pointer-events-none z-[100]">
          {[...Array(30)].map((_, i) => (
            <motion.div
              key={i}
              className="absolute w-2 h-2 rounded-full"
              style={{
                background: ['#10b981', '#3b82f6', '#f59e0b', '#ef4444', '#8b5cf6'][i % 5],
                left: `${Math.random() * 100}%`,
                top: '-10px',
              }}
              animate={{
                y: window.innerHeight + 100,
                rotate: Math.random() * 360,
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

      {/* Minimized Icon - Shows when character is hidden */}
      <AnimatePresence>
        {!isVisible && currentState && (
          <motion.button
            initial={{ scale: 0, opacity: 0 }}
            animate={{ scale: 1, opacity: 1 }}
            exit={{ scale: 0, opacity: 0 }}
            whileHover={{ scale: 1.1 }}
            whileTap={{ scale: 0.95 }}
            onClick={() => setIsVisible(true)}
            className="fixed bottom-6 end-6 w-16 h-16 bg-gradient-to-br from-purple-500 via-pink-500 to-purple-600 rounded-full shadow-2xl flex items-center justify-center z-50 cursor-pointer"
            style={{ direction: 'ltr' }}
            title={isAr ? 'افتح المساعد' : 'Open Helper'}
          >
            {/* Pulse animation */}
            <motion.div
              className="absolute inset-0 rounded-full bg-purple-400"
              animate={{
                scale: [1, 1.4, 1],
                opacity: [0.6, 0, 0.6],
              }}
              transition={{
                duration: 2,
                repeat: Infinity,
                ease: "easeInOut"
              }}
            />
            {/* Character icon */}
            <Sparkles className="w-7 h-7 text-white relative z-10" />
          </motion.button>
        )}
      </AnimatePresence>

      {/* Toggle button (always visible for authenticated users, hidden on AI Coach) */}
      {isAuthenticated && location.pathname !== '/ai-coach' && (
        <motion.button
          onClick={handleToggleVisibility}
          className="fixed bottom-24 end-5 z-40 w-12 h-12 rounded-full bg-gradient-to-br from-purple-500 to-pink-600 shadow-lg flex items-center justify-center text-white"
          whileHover={{ scale: 1.1 }}
          whileTap={{ scale: 0.95 }}
          initial={{ opacity: 0, scale: 0 }}
          animate={{ opacity: 1, scale: 1 }}
          transition={{ delay: 2 }}
        >
          {isHidden ? <Sparkles className="w-5 h-5" /> : <X className="w-4 h-4" />}
        </motion.button>
      )}

      {/* Character widget */}
      <AnimatePresence>
        {isVisible && !isHidden && (
          <motion.div
            initial={{ opacity: 0, y: 40, scale: 0.8 }}
            animate={{ opacity: 1, y: 0, scale: 1 }}
            exit={{ opacity: 0, y: 40, scale: 0.8 }}
            transition={{ type: 'spring', stiffness: 300, damping: 25 }}
            className="fixed bottom-28 end-5 z-50 max-w-sm"
            dir={isAr ? 'rtl' : 'ltr'}
          >
            <div className="relative bg-gradient-to-br from-white to-purple-50 dark:from-gray-800 dark:to-purple-900/20 rounded-2xl shadow-2xl border-2 border-purple-200 dark:border-purple-800 p-5 backdrop-blur-sm">
              {/* Minimize button */}
              <button
                onClick={handleMinimize}
                className="absolute -top-2 -end-2 w-6 h-6 bg-white dark:bg-gray-700 rounded-full shadow-md flex items-center justify-center hover:bg-gray-100 dark:hover:bg-gray-600 transition-colors z-10"
                title={isAr ? 'تصغير' : 'Minimize'}
              >
                <svg className="w-3 h-3 text-gray-600 dark:text-gray-300" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 9l-7 7-7-7" />
                </svg>
              </button>

              {/* Animated Character Avatar */}
              <motion.div
                className="flex items-start gap-4"
              >
                {/* Character with animations */}
                <motion.div
                  className="w-20 h-20 rounded-full bg-gradient-to-br from-purple-500 via-pink-500 to-purple-600 flex items-center justify-center flex-shrink-0 shadow-2xl relative overflow-visible"
                  animate={ANIMATION_VARIANTS[currentState.animation]}
                >
                  {/* Character face/eyes */}
                  <div className="relative w-full h-full flex items-center justify-center">
                    {/* Sparkle effect */}
                    <motion.div
                      className="absolute inset-0 rounded-full bg-gradient-to-br from-yellow-300/30 to-pink-300/30"
                      animate={{
                        scale: [1, 1.2, 1],
                        opacity: [0.5, 0.8, 0.5],
                      }}
                      transition={{
                        duration: 2,
                        repeat: Infinity,
                        ease: "easeInOut"
                      }}
                    />
                    {/* Character icon */}
                    <Icon className="w-10 h-10 text-white relative z-10" />
                  </div>

                  {/* Floating particles around character */}
                  {[...Array(3)].map((_, i) => (
                    <motion.div
                      key={i}
                      className="absolute w-2 h-2 bg-yellow-300 rounded-full"
                      style={{
                        top: `${20 + i * 20}%`,
                        left: i % 2 === 0 ? '-10%' : '110%',
                      }}
                      animate={{
                        y: [-10, 10, -10],
                        opacity: [0, 1, 0],
                      }}
                      transition={{
                        duration: 2,
                        repeat: Infinity,
                        delay: i * 0.4,
                      }}
                    />
                  ))}
                </motion.div>

                <div className="flex-1 pt-1">
                  {/* Main message */}
                  <p className="text-sm font-medium text-gray-800 dark:text-white leading-relaxed mb-3">
                    {message}
                  </p>

                  {/* Selected response */}
                  {selectedResponse && (
                    <motion.p
                      initial={{ opacity: 0, y: -10 }}
                      animate={{ opacity: 1, y: 0 }}
                      className="text-sm text-gray-600 dark:text-gray-300 bg-purple-100 dark:bg-purple-900/30 rounded-lg p-3 mb-3"
                    >
                      {selectedResponse}
                    </motion.p>
                  )}

                  {/* Action buttons */}
                  {currentState.buttons && !selectedResponse && (
                    <div className="flex flex-col gap-2">
                      {currentState.buttons.map((btn, i) => (
                        <button
                          key={i}
                          onClick={() => handleButtonClick(btn)}
                          className="text-xs font-medium text-purple-700 dark:text-purple-300 bg-purple-100 dark:bg-purple-900/30 hover:bg-purple-200 dark:hover:bg-purple-900/50 rounded-lg px-3 py-2 transition-colors text-start"
                        >
                          {isAr ? btn.label_ar : btn.label}
                        </button>
                      ))}
                    </div>
                  )}
                </div>
              </motion.div>

              {/* FAQ Navigation - Only on landing page */}
              {!isAuthenticated && location.pathname === '/' && LANDING_SCENARIOS.length > 1 && (
                <div className="mt-4 pt-4 border-t border-purple-200 dark:border-purple-800 flex items-center justify-between">
                  <button
                    onClick={handlePrevScenario}
                    className="text-xs text-purple-600 dark:text-purple-400 hover:text-purple-800 dark:hover:text-purple-300 transition-colors"
                  >
                    {isAr ? 'السابق' : 'Previous'}
                  </button>
                  <div className="flex gap-1">
                    {LANDING_SCENARIOS.map((_, index) => (
                      <div
                        key={index}
                        className={`w-1.5 h-1.5 rounded-full transition-colors ${
                          index === currentScenarioIndex
                            ? 'bg-purple-600 dark:bg-purple-400'
                            : 'bg-purple-200 dark:bg-purple-800'
                        }`}
                      />
                    ))}
                  </div>
                  <button
                    onClick={handleNextScenario}
                    className="text-xs text-purple-600 dark:text-purple-400 hover:text-purple-800 dark:hover:text-purple-300 transition-colors"
                  >
                    {isAr ? 'التالي' : 'Next'}
                  </button>
                </div>
              )}

              {/* Speech bubble tail */}
              <div className="absolute -bottom-2 end-8 w-4 h-4 bg-purple-50 dark:bg-purple-900/20 rotate-45 border-r-2 border-b-2 border-purple-200 dark:border-purple-800" />
            </div>
          </motion.div>
        )}
      </AnimatePresence>
    </>
  );
}

// Helper functions to trigger character events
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
