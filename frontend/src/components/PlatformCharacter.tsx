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
    message: 'Welcome! Ready to start learning?',
    message_ar: 'مرحباً! هل أنت مستعد لبدء التعلم؟',
    icon: 'sparkles',
    animation: 'wave',
    buttons: [
      {
        label: 'Tell me more',
        label_ar: 'أخبرني المزيد',
        response: 'E-USAM combines gamification with AI coaching to make learning fun and effective!',
        response_ar: 'يجمع E-USAM بين الألعاب والتدريب بالذكاء الاصطناعي لجعل التعلم ممتعاً وفعالاً!'
      },
      {
        label: 'What can I learn?',
        label_ar: 'ماذا يمكنني أن أتعلم؟',
        response: 'We offer courses in Web Development, Data Science, Digital Marketing, and more!',
        response_ar: 'نقدم دورات في تطوير الويب وعلوم البيانات والتسويق الرقمي والمزيد!'
      }
    ]
  },
  {
    id: 'landing_explore',
    message: 'Great to see you here!',
    message_ar: 'سعيد برؤيتك هنا!',
    icon: 'star',
    animation: 'bounce',
    buttons: [
      {
        label: 'How does it work?',
        label_ar: 'كيف يعمل؟',
        response: 'Learn through interactive cards, quizzes, and real-world challenges. Earn points and level up!',
        response_ar: 'تعلم من خلال البطاقات التفاعلية والاختبارات والتحديات الواقعية. اكسب النقاط وارتقِ بمستواك!'
      },
      {
        label: 'Is it free?',
        label_ar: 'هل هو مجاني؟',
        response: 'Yes! We have many free courses to get you started on your learning journey.',
        response_ar: 'نعم! لدينا العديد من الدورات المجانية لبدء رحلة التعلم الخاصة بك.'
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
      // Show landing scenario after 3 seconds
      const timer = setTimeout(() => {
        const scenario = LANDING_SCENARIOS[Math.floor(Math.random() * LANDING_SCENARIOS.length)];
        if (!wasRecentlyDismissed(scenario.id)) {
          setCurrentState(scenario);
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

  const handleDismiss = () => {
    if (currentState) {
      markDismissed(currentState.id);
    }
    setIsVisible(false);
    setSelectedResponse(null);
    setTimeout(() => setCurrentState(null), 300);
  };

  const handleButtonClick = (button: any) => {
    setSelectedResponse(isAr ? button.response_ar : button.response);
  };

  const handleToggleVisibility = () => {
    setIsHidden(!isHidden);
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
              {/* Close button */}
              <button
                onClick={handleDismiss}
                className="absolute -top-2 -end-2 w-6 h-6 bg-white dark:bg-gray-700 rounded-full shadow-md flex items-center justify-center hover:bg-gray-100 dark:hover:bg-gray-600 transition-colors z-10"
              >
                <X className="w-3 h-3 text-gray-600 dark:text-gray-300" />
              </button>

              {/* Character avatar with animation */}
              <motion.div
                className="flex items-start gap-4"
                animate={ANIMATION_VARIANTS[currentState.animation]}
              >
                <div className="w-14 h-14 rounded-full bg-gradient-to-br from-purple-500 to-pink-600 flex items-center justify-center flex-shrink-0 shadow-lg">
                  <Icon className="w-7 h-7 text-white" />
                </div>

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
