import { createContext, useContext, useState, useCallback, useEffect } from 'react';
import { useQueryClient } from '@tanstack/react-query';
import AchievementPopup, { AchievementData } from '@/components/AchievementPopup';
import { toast } from 'sonner';

interface AchievementContextType {
  showAchievement: (achievement: AchievementData) => void;
  showBadge: (badge: {
    title: string;
    titleAr?: string;
    icon: string;
    xpReward: number;
    description?: string;
    descriptionAr?: string;
  }) => void;
  showLevelUp: (level: number, xpEarned: number) => void;
  showMilestone: (milestone: string, xpEarned: number) => void;
  showStreak: (days: number, xpEarned?: number) => void;
  showWeeklyGoalComplete: (cardsCompleted: number, xpEarned?: number) => void;
  hideAchievement: () => void;
}

const AchievementContext = createContext<AchievementContextType | null>(null);

export function AchievementProvider({ children }: { children: React.ReactNode }) {
  const [currentAchievement, setCurrentAchievement] = useState<AchievementData | null>(null);
  const [isOpen, setIsOpen] = useState(false);
  const [queue, setQueue] = useState<AchievementData[]>([]);

  // Process queue
  useEffect(() => {
    if (!isOpen && queue.length > 0) {
      const [next, ...rest] = queue;
      setCurrentAchievement(next);
      setIsOpen(true);
      setQueue(rest);
    }
  }, [isOpen, queue]);

  const showAchievement = useCallback((achievement: AchievementData) => {
    if (isOpen) {
      setQueue(prev => [...prev, achievement]);
    } else {
      setCurrentAchievement(achievement);
      setIsOpen(true);
    }
  }, [isOpen]);

  const hideAchievement = useCallback(() => {
    setIsOpen(false);
    setCurrentAchievement(null);
  }, []);

  const showBadge = useCallback((badge: {
    title: string;
    titleAr?: string;
    icon: string;
    xpReward: number;
    description?: string;
    descriptionAr?: string;
  }) => {
    showAchievement({
      type: 'badge',
      title: badge.title,
      titleAr: badge.titleAr,
      icon: badge.icon,
      xpEarned: badge.xpReward,
      description: badge.description,
      descriptionAr: badge.descriptionAr,
    });
  }, [showAchievement]);

  const showLevelUp = useCallback((level: number, xpEarned: number) => {
    showAchievement({
      type: 'level_up',
      title: `Level ${level} Reached!`,
      titleAr: `وصلت للمستوى ${level}!`,
      xpEarned,
      icon: '⭐',
    });
  }, [showAchievement]);

  const showMilestone = useCallback((milestone: string, xpEarned: number) => {
    showAchievement({
      type: 'milestone',
      title: milestone,
      xpEarned,
      icon: '🎯',
    });
  }, [showAchievement]);

  const showStreak = useCallback((days: number, xpEarned = 0) => {
    showAchievement({
      type: 'streak',
      title: `${days} Day Streak!`,
      titleAr: `${days} يوم متتالي!`,
      xpEarned,
      icon: '🔥',
    });
  }, [showAchievement]);

  const showWeeklyGoalComplete = useCallback((cardsCompleted: number, xpEarned = 0) => {
    showAchievement({
      type: 'weekly_goal',
      title: 'Weekly Goal Complete!',
      titleAr: 'اكتمال الهدف الأسبوعي!',
      description: `You completed ${cardsCompleted} cards this week`,
      descriptionAr: `أكملت ${cardsCompleted} بطاقة هذا الأسبوع`,
      xpEarned,
      icon: '⚡',
    });
  }, [showAchievement]);

  return (
    <AchievementContext.Provider
      value={{
        showAchievement,
        showBadge,
        showLevelUp,
        showMilestone,
        showStreak,
        showWeeklyGoalComplete,
        hideAchievement,
      }}
    >
      {children}
      {currentAchievement && (
        <AchievementPopup
          achievement={currentAchievement}
          isOpen={isOpen}
          onClose={hideAchievement}
        />
      )}
    </AchievementContext.Provider>
  );
}

export function useAchievement() {
  const context = useContext(AchievementContext);
  if (!context) {
    throw new Error('useAchievement must be used within an AchievementProvider');
  }
  return context;
}

// Hook to listen for gamification events
export function useGamificationEvents() {
  const queryClient = useQueryClient();
  const { showBadge, showLevelUp, showMilestone, showStreak, showWeeklyGoalComplete } = useAchievement();

  // This can be called when mutations complete to check for new achievements
  const checkForNewAchievements = useCallback(async () => {
    // Fetch recent badges to check for new ones
    try {
      // The actual implementation would check the API for new badges/achievements
      // This is a placeholder for the pattern
    } catch (error) {
      console.error('Failed to check achievements:', error);
    }
  }, []);

  return { checkForNewAchievements };
}