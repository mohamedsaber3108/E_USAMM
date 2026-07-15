import { useState } from 'react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { motion, AnimatePresence } from 'framer-motion';
import { Target, CheckCircle, ChevronDown, ChevronUp } from 'lucide-react';
import { useTranslation } from 'react-i18next';
import { gamificationApi } from '@/api';
import { Button } from '@/components/ui/button';
import { Progress } from '@/components/ui/progress';

export default function WeeklyGoalWidget() {
  const { t, i18n } = useTranslation();
  const isAr = i18n.language === 'ar';
  const queryClient = useQueryClient();
  const [isExpanded, setIsExpanded] = useState(false);
  const [selectedGoal, setSelectedGoal] = useState<number | null>(null);

  const { data: goalData, isLoading } = useQuery({
    queryKey: ['weekly-goal'],
    queryFn: () => gamificationApi.fetchWeeklyGoal(),
  });

  const setGoalMutation = useMutation({
    mutationFn: (goalCards: number) => gamificationApi.setWeeklyGoal(goalCards),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['weekly-goal'] });
    },
  });

  const goal = goalData?.data;
  const goalOptions = [5, 7, 10, 14, 21];

  const handleSetGoal = (goalCards: number) => {
    setGoalMutation.mutate(goalCards);
    setSelectedGoal(null);
  };

  if (isLoading) {
    return (
      <div className="bg-white dark:bg-gray-800 rounded-xl p-4 shadow-sm border border-gray-200 dark:border-gray-700">
        <div className="animate-pulse">
          <div className="h-4 bg-gray-200 dark:bg-gray-700 rounded w-1/2 mb-2" />
          <div className="h-2 bg-gray-200 dark:bg-gray-700 rounded w-full" />
        </div>
      </div>
    );
  }

  if (!goal) return null;

  const progressPercentage = goal.progress_percentage;
  const isCompleted = goal.is_completed;

  return (
    <div
      className="bg-white dark:bg-gray-800 rounded-xl shadow-sm border border-gray-200 dark:border-gray-700 overflow-hidden"
      dir={isAr ? 'rtl' : 'ltr'}
    >
      {/* Header */}
      <div
        className="p-4 cursor-pointer hover:bg-gray-50 dark:hover:bg-gray-700/50 transition-colors"
        onClick={() => setIsExpanded(!isExpanded)}
      >
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-3">
            <div className={`w-10 h-10 rounded-lg flex items-center justify-center ${
              isCompleted
                ? 'bg-green-100 dark:bg-green-900/30'
                : 'bg-teal-100 dark:bg-teal-900/30'
            }`}>
              {isCompleted ? (
                <CheckCircle className="w-5 h-5 text-green-600 dark:text-green-400" />
              ) : (
                <Target className="w-5 h-5 text-teal-600 dark:text-teal-400" />
              )}
            </div>
            <div>
              <h3 className="font-semibold text-gray-900 dark:text-white">
                {t('weeklyGoal.title')}
              </h3>
              <p className="text-sm text-gray-500 dark:text-gray-400">
                {goal.completed_cards}/{goal.goal_cards} {t('weeklyGoal.cards')}
              </p>
            </div>
          </div>
          <div className="flex items-center gap-2">
            <span className="text-sm font-medium text-gray-600 dark:text-gray-300">
              {Math.round(progressPercentage)}%
            </span>
            {isExpanded ? (
              <ChevronUp className="w-4 h-4 text-gray-400" />
            ) : (
              <ChevronDown className="w-4 h-4 text-gray-400" />
            )}
          </div>
        </div>

        {/* Progress bar */}
        <div className="mt-3">
          <Progress value={progressPercentage} className="h-2" />
        </div>

        {/* Days remaining */}
        {!isCompleted && goal.days_remaining > 0 && (
          <p className="text-xs text-gray-500 dark:text-gray-400 mt-2">
            {goal.days_remaining} {t('weeklyGoal.daysRemaining')}
          </p>
        )}

        {/* Completion message */}
        {isCompleted && (
          <motion.p
            initial={{ opacity: 0, y: -10 }}
            animate={{ opacity: 1, y: 0 }}
            className="text-sm text-green-600 dark:text-green-400 font-medium mt-2"
          >
            🎉 {t('weeklyGoal.completed')}
          </motion.p>
        )}
      </div>

      {/* Expanded content */}
      <AnimatePresence>
        {isExpanded && (
          <motion.div
            initial={{ height: 0, opacity: 0 }}
            animate={{ height: 'auto', opacity: 1 }}
            exit={{ height: 0, opacity: 0 }}
            transition={{ duration: 0.2 }}
            className="border-t border-gray-200 dark:border-gray-700"
          >
            <div className="p-4 space-y-4">
              {/* Weekly XP */}
              {goal.weekly_xp !== undefined && (
                <div className="flex items-center justify-between text-sm">
                  <span className="text-gray-500 dark:text-gray-400">{t('weeklyGoal.weeklyXP')}</span>
                  <span className="font-semibold text-yellow-600 dark:text-yellow-400">
                    +{goal.weekly_xp} XP
                  </span>
                </div>
              )}

              {/* Change goal */}
              <div>
                <p className="text-sm text-gray-600 dark:text-gray-300 mb-2">
                  {t('weeklyGoal.changeGoal')}
                </p>
                <div className="flex flex-wrap gap-2">
                  {goalOptions.map((option) => (
                    <button
                      key={option}
                      onClick={() => handleSetGoal(option)}
                      disabled={setGoalMutation.isPending}
                      className={`px-3 py-1.5 rounded-lg text-sm font-medium transition-colors ${
                        goal.goal_cards === option
                          ? 'bg-teal-600 text-white'
                          : 'bg-gray-100 dark:bg-gray-700 text-gray-700 dark:text-gray-300 hover:bg-gray-200 dark:hover:bg-gray-600'
                      }`}
                    >
                      {option} {t('weeklyGoal.cardsPerWeek')}
                    </button>
                  ))}
                </div>
              </div>
            </div>
          </motion.div>
        )}
      </AnimatePresence>
    </div>
  );
}