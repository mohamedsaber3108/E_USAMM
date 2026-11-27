import { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { AnimatePresence } from 'framer-motion';
import { motion } from '@/lib/motion';
import { useTranslation } from 'react-i18next';
import { X, BookOpen, Sparkles, Target, Compass, ArrowRight } from 'lucide-react';
import { Button } from '@/components/ui/button';

interface LearningOnboardingModalProps {
  isOpen: boolean;
  onClose: () => void;
}

export default function LearningOnboardingModal({ isOpen, onClose }: LearningOnboardingModalProps) {
  const { t, i18n } = useTranslation();
  const isAr = i18n.language === 'ar';
  const navigate = useNavigate();
  const [selectedPath, setSelectedPath] = useState<string | null>(null);

  // Handle ESC key
  useEffect(() => {
    const handleEscape = (e: KeyboardEvent) => {
      if (e.key === 'Escape' && isOpen) {
        onClose();
      }
    };

    document.addEventListener('keydown', handleEscape);
    return () => document.removeEventListener('keydown', handleEscape);
  }, [isOpen, onClose]);

  const handlePathSelection = (path: 'self-directed' | 'masar-guided') => {
    setSelectedPath(path);

    // Store selection
    localStorage.setItem('onboarding_completed', 'true');
    localStorage.setItem('learning_path_choice', path);

    // Navigate based on selection
    if (path === 'self-directed') {
      setTimeout(() => {
        navigate('/courses');
        onClose();
      }, 300);
    } else {
      setTimeout(() => {
        navigate('/ai-coach');
        onClose();
      }, 300);
    }
  };

  const handleDismiss = () => {
    localStorage.setItem('onboarding_dismissed_at', new Date().toISOString());
    onClose();
  };

  if (!isOpen) return null;

  return (
    <AnimatePresence>
      <div className="fixed inset-0 z-50 flex items-center justify-center p-4">
        {/* Backdrop */}
        <motion.div
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
          exit={{ opacity: 0 }}
          onClick={handleDismiss}
          className="absolute inset-0 bg-black/60 backdrop-blur-sm"
        />

        {/* Modal */}
        <motion.div
          initial={{ opacity: 0, scale: 0.95, y: 20 }}
          animate={{ opacity: 1, scale: 1, y: 0 }}
          exit={{ opacity: 0, scale: 0.95, y: 20 }}
          transition={{ type: 'spring', duration: 0.5 }}
          className="relative w-full max-w-4xl bg-gradient-to-br from-white via-purple-50/30 to-pink-50/30 dark:from-gray-900 dark:via-purple-900/20 dark:to-pink-900/20 rounded-3xl shadow-2xl overflow-hidden"
        >
          {/* Close button */}
          <button
            onClick={handleDismiss}
            className="absolute top-4 right-4 z-10 p-2 rounded-full bg-white/80 dark:bg-gray-800/80 hover:bg-white dark:hover:bg-gray-800 transition-colors"
          >
            <X className="w-5 h-5 text-gray-600 dark:text-gray-400" />
          </button>

          {/* Header */}
          <div className="relative overflow-hidden bg-gradient-to-r from-purple-600 via-pink-600 to-purple-600 p-8 text-white">
            <motion.div
              animate={{
                backgroundPosition: ['0% 50%', '100% 50%', '0% 50%'],
              }}
              transition={{
                duration: 10,
                repeat: Infinity,
                ease: 'linear',
              }}
              className="absolute inset-0 bg-gradient-to-r from-purple-600 via-pink-600 to-purple-600 opacity-50"
              style={{ backgroundSize: '200% 200%' }}
            />

            <div className="relative z-10 text-center">
              <motion.div
                initial={{ scale: 0 }}
                animate={{ scale: 1 }}
                transition={{ delay: 0.2, type: 'spring' }}
                className="inline-flex items-center justify-center w-20 h-20 mb-4 bg-white/20 rounded-full"
              >
                <Sparkles className="w-10 h-10" />
              </motion.div>

              <h2 className="text-3xl md:text-4xl font-bold mb-2">
                {isAr ? 'مرحباً في رحلتك التعليمية!' : 'Welcome to Your Learning Journey!'}
              </h2>
              <p className="text-lg text-purple-100">
                {isAr
                  ? 'كيف تريد أن تبدأ مغامرتك التعليمية؟'
                  : 'How would you like to begin your learning adventure?'}
              </p>
            </div>
          </div>

          {/* Content */}
          <div className="p-8">
            <div className="grid md:grid-cols-2 gap-6">
              {/* Self-Directed Path */}
              <motion.div
                whileHover={{ scale: 1.02, y: -5 }}
                whileTap={{ scale: 0.98 }}
                onClick={() => handlePathSelection('self-directed')}
                className={`relative cursor-pointer rounded-2xl p-6 border-2 transition-all ${
                  selectedPath === 'self-directed'
                    ? 'border-blue-500 bg-blue-50 dark:bg-blue-900/20'
                    : 'border-gray-200 dark:border-gray-700 bg-white dark:bg-gray-800 hover:border-blue-300 dark:hover:border-blue-700'
                }`}
              >
                <div className="flex items-center justify-center w-16 h-16 mb-4 bg-gradient-to-br from-blue-500 to-cyan-500 rounded-xl">
                  <BookOpen className="w-8 h-8 text-white" />
                </div>

                <h3 className="text-xl font-bold text-gray-900 dark:text-white mb-2">
                  {isAr ? 'استكشف بنفسك' : 'Browse Courses Myself'}
                </h3>

                <p className="text-gray-600 dark:text-gray-400 mb-4">
                  {isAr
                    ? 'تصفح كتالوج الدورات الكامل واختر ما يثير اهتمامك. مثالي للمتعلمين المستقلين!'
                    : 'Explore our full course catalog and choose what interests you. Perfect for self-directed learners!'}
                </p>

                <ul className="space-y-2 mb-4">
                  {[
                    isAr ? '🎯 تحكم كامل في مسارك' : '🎯 Full control over your path',
                    isAr ? '📚 تصفح جميع الدورات' : '📚 Browse all courses',
                    isAr ? '⚡ ابدأ فوراً' : '⚡ Start immediately',
                  ].map((feature, idx) => (
                    <li key={idx} className="text-sm text-gray-700 dark:text-gray-300">
                      {feature}
                    </li>
                  ))}
                </ul>

                <div className="flex items-center justify-between">
                  <span className="text-sm font-medium text-blue-600 dark:text-blue-400">
                    {isAr ? 'تصفح الدورات →' : 'Browse Courses →'}
                  </span>
                  <ArrowRight className="w-5 h-5 text-blue-600 dark:text-blue-400" />
                </div>
              </motion.div>

              {/* Masar-Guided Path */}
              <motion.div
                whileHover={{ scale: 1.02, y: -5 }}
                whileTap={{ scale: 0.98 }}
                onClick={() => handlePathSelection('masar-guided')}
                className={`relative cursor-pointer rounded-2xl p-6 border-2 transition-all ${
                  selectedPath === 'masar-guided'
                    ? 'border-purple-500 bg-purple-50 dark:bg-purple-900/20'
                    : 'border-gray-200 dark:border-gray-700 bg-white dark:bg-gray-800 hover:border-purple-300 dark:hover:border-purple-700'
                }`}
              >
                {/* Recommended Badge */}
                <div className="absolute top-4 right-4">
                  <span className="px-3 py-1 text-xs font-semibold bg-gradient-to-r from-purple-600 to-pink-600 text-white rounded-full">
                    {isAr ? 'موصى به' : 'Recommended'}
                  </span>
                </div>

                <div className="flex items-center justify-center w-16 h-16 mb-4 bg-gradient-to-br from-purple-500 to-pink-500 rounded-xl">
                  <Compass className="w-8 h-8 text-white" />
                </div>

                <h3 className="text-xl font-bold text-gray-900 dark:text-white mb-2">
                  {isAr ? 'دع مسار يرشدك' : 'Let Masar Guide Me'}
                </h3>

                <p className="text-gray-600 dark:text-gray-400 mb-4">
                  {isAr
                    ? 'سيقوم مسار AI بفهم أهدافك وتقييم مستواك وإنشاء مسار تعليمي مخصص لك!'
                    : "Masar AI will understand your goals, assess your level, and create a personalized learning path just for you!"}
                </p>

                <ul className="space-y-2 mb-4">
                  {[
                    isAr ? '🤖 توصيات ذكية بالذكاء الاصطناعي' : '🤖 AI-powered recommendations',
                    isAr ? '🎓 مسار مخصص لأهدافك' : '🎓 Customized to your goals',
                    isAr ? '📊 تقييم مستواك' : '📊 Level assessment included',
                  ].map((feature, idx) => (
                    <li key={idx} className="text-sm text-gray-700 dark:text-gray-300">
                      {feature}
                    </li>
                  ))}
                </ul>

                <div className="flex items-center justify-between">
                  <span className="text-sm font-medium text-purple-600 dark:text-purple-400">
                    {isAr ? 'ابدأ مع مسار →' : 'Start with Masar →'}
                  </span>
                  <Target className="w-5 h-5 text-purple-600 dark:text-purple-400" />
                </div>
              </motion.div>
            </div>

            {/* Footer */}
            <div className="mt-6 text-center">
              <p className="text-sm text-gray-500 dark:text-gray-400">
                {isAr
                  ? 'لا تقلق! يمكنك تغيير اختيارك في أي وقت من الإعدادات'
                  : "Don't worry! You can change your choice anytime from settings"}
              </p>
            </div>
          </div>
        </motion.div>
      </div>
    </AnimatePresence>
  );
}
