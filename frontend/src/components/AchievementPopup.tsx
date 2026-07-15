import { useEffect, useState } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import { X, Trophy, Star, Zap, Target, Flame } from 'lucide-react';
import { useTranslation } from 'react-i18next';

export interface AchievementData {
  type: 'badge' | 'level_up' | 'milestone' | 'streak' | 'weekly_goal';
  title: string;
  titleAr?: string;
  description?: string;
  descriptionAr?: string;
  icon?: string;
  colorHex?: string;
  xpEarned?: number;
  imageUrl?: string;
}

interface AchievementPopupProps {
  achievement: AchievementData;
  isOpen: boolean;
  onClose: () => void;
  autoCloseDelay?: number;
}

const typeIcons = {
  badge: Trophy,
  level_up: Star,
  milestone: Target,
  streak: Flame,
  weekly_goal: Zap,
};

const typeColors = {
  badge: 'from-yellow-400 to-amber-500',
  level_up: 'from-purple-400 to-purple-600',
  milestone: 'from-blue-400 to-blue-600',
  streak: 'from-orange-400 to-red-500',
  weekly_goal: 'from-green-400 to-emerald-500',
};

export default function AchievementPopup({
  achievement,
  isOpen,
  onClose,
  autoCloseDelay = 5000,
}: AchievementPopupProps) {
  const { t, i18n } = useTranslation();
  const isAr = i18n.language === 'ar';
  const [progress, setProgress] = useState(100);

  const Icon = typeIcons[achievement.type] || Trophy;
  const gradient = typeColors[achievement.type] || 'from-gray-400 to-gray-600';

  // Auto-close with progress bar
  useEffect(() => {
    if (!isOpen) {
      setProgress(100);
      return;
    }

    const startTime = Date.now();
    const interval = setInterval(() => {
      const elapsed = Date.now() - startTime;
      const remaining = Math.max(0, 100 - (elapsed / autoCloseDelay) * 100);
      setProgress(remaining);
      if (remaining === 0) {
        clearInterval(interval);
        onClose();
      }
    }, 50);

    return () => clearInterval(interval);
  }, [isOpen, autoCloseDelay, onClose]);

  const title = isAr && achievement.titleAr ? achievement.titleAr : achievement.title;
  const description = isAr && achievement.descriptionAr ? achievement.descriptionAr : achievement.description;

  return (
    <AnimatePresence>
      {isOpen && (
        <motion.div
          initial={{ opacity: 0, y: -50, scale: 0.8 }}
          animate={{ opacity: 1, y: 0, scale: 1 }}
          exit={{ opacity: 0, y: -50, scale: 0.8 }}
          transition={{ type: 'spring', damping: 20, stiffness: 300 }}
          className="fixed top-4 right-4 z-[100] max-w-sm"
          dir={isAr ? 'rtl' : 'ltr'}
        >
          <div className="bg-white dark:bg-gray-800 rounded-2xl shadow-2xl overflow-hidden border border-gray-200 dark:border-gray-700">
            {/* Progress bar */}
            <div className="h-1 bg-gray-200 dark:bg-gray-700">
              <motion.div
                className={`h-full bg-gradient-to-r ${gradient}`}
                style={{ width: `${progress}%` }}
                transition={{ duration: 0.1 }}
              />
            </div>

            <div className="p-4">
              <div className="flex items-start gap-4">
                {/* Icon */}
                <motion.div
                  initial={{ rotate: -180, scale: 0 }}
                  animate={{ rotate: 0, scale: 1 }}
                  transition={{ delay: 0.2, type: 'spring', damping: 15 }}
                  className={`w-14 h-14 rounded-xl bg-gradient-to-br ${gradient} flex items-center justify-center shadow-lg flex-shrink-0`}
                >
                  {achievement.icon ? (
                    <span className="text-2xl">{achievement.icon}</span>
                  ) : (
                    <Icon className="w-7 h-7 text-white" />
                  )}
                </motion.div>

                {/* Content */}
                <div className="flex-1 min-w-0">
                  <div className="flex items-center justify-between gap-2">
                    <motion.p
                      initial={{ opacity: 0, x: 20 }}
                      animate={{ opacity: 1, x: 0 }}
                      transition={{ delay: 0.1 }}
                      className="text-xs font-medium text-gray-500 dark:text-gray-400 uppercase tracking-wider"
                    >
                      {t(`achievements.types.${achievement.type}`)}
                    </motion.p>
                    <button
                      onClick={onClose}
                      className="text-gray-400 hover:text-gray-600 dark:hover:text-gray-300 transition-colors"
                    >
                      <X className="w-4 h-4" />
                    </button>
                  </div>

                  <motion.h3
                    initial={{ opacity: 0, x: 20 }}
                    animate={{ opacity: 1, x: 0 }}
                    transition={{ delay: 0.15 }}
                    className="text-lg font-bold text-gray-900 dark:text-white mt-1 truncate"
                  >
                    {title}
                  </motion.h3>

                  {description && (
                    <motion.p
                      initial={{ opacity: 0, x: 20 }}
                      animate={{ opacity: 1, x: 0 }}
                      transition={{ delay: 0.2 }}
                      className="text-sm text-gray-600 dark:text-gray-300 mt-1 line-clamp-2"
                    >
                      {description}
                    </motion.p>
                  )}

                  {achievement.xpEarned && achievement.xpEarned > 0 && (
                    <motion.div
                      initial={{ opacity: 0, scale: 0.8 }}
                      animate={{ opacity: 1, scale: 1 }}
                      transition={{ delay: 0.25 }}
                      className="flex items-center gap-1.5 mt-2"
                    >
                      <Zap className="w-4 h-4 text-yellow-500" />
                      <span className="text-sm font-semibold text-yellow-600 dark:text-yellow-400">
                        +{achievement.xpEarned} XP
                      </span>
                    </motion.div>
                  )}
                </div>
              </div>
            </div>

            {/* Shine effect */}
            <motion.div
              initial={{ x: '-100%' }}
              animate={{ x: '200%' }}
              transition={{ delay: 0.3, duration: 0.8, ease: 'easeInOut' }}
              className="absolute inset-0 bg-gradient-to-r from-transparent via-white/20 to-transparent pointer-events-none"
            />
          </div>
        </motion.div>
      )}
    </AnimatePresence>
  );
}

// Toast-style notification for quick achievements
export function AchievementToast({ achievement }: { achievement: AchievementData }) {
  const { t, i18n } = useTranslation();
  const isAr = i18n.language === 'ar';
  const Icon = typeIcons[achievement.type] || Trophy;
  const gradient = typeColors[achievement.type] || 'from-gray-400 to-gray-600';

  const title = isAr && achievement.titleAr ? achievement.titleAr : achievement.title;

  return (
    <motion.div
      initial={{ opacity: 0, x: 50, scale: 0.9 }}
      animate={{ opacity: 1, x: 0, scale: 1 }}
      exit={{ opacity: 0, x: 50, scale: 0.9 }}
      className="flex items-center gap-3 bg-white dark:bg-gray-800 rounded-xl shadow-lg p-3 border border-gray-200 dark:border-gray-700"
      dir={isAr ? 'rtl' : 'ltr'}
    >
      <div className={`w-10 h-10 rounded-lg bg-gradient-to-br ${gradient} flex items-center justify-center`}>
        {achievement.icon ? (
          <span className="text-lg">{achievement.icon}</span>
        ) : (
          <Icon className="w-5 h-5 text-white" />
        )}
      </div>
      <div className="flex-1 min-w-0">
        <p className="text-xs text-gray-500 dark:text-gray-400 uppercase">
          {t(`achievements.types.${achievement.type}`)}
        </p>
        <p className="font-semibold text-gray-900 dark:text-white truncate">{title}</p>
      </div>
      {achievement.xpEarned && achievement.xpEarned > 0 && (
        <span className="text-sm font-bold text-yellow-600 dark:text-yellow-400">
          +{achievement.xpEarned} XP
        </span>
      )}
    </motion.div>
  );
}