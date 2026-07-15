import { useTranslation } from 'react-i18next';
import { Trophy } from 'lucide-react';

// Level names mapping
const levelNames: Record<number, string> = {
  1: 'Explorer',
  2: 'Learner',
  3: 'Practitioner',
  4: 'Builder',
  5: 'Specialist',
  6: 'Expert',
  7: 'Mentor',
  8: 'Master',
  9: 'Pioneer',
  10: 'Luminary',
};

// Level colors
const levelColors: Record<number, string> = {
  1: 'text-gray-600',
  2: 'text-green-600',
  3: 'text-blue-600',
  4: 'text-purple-600',
  5: 'text-amber-600',
  6: 'text-rose-600',
  7: 'text-teal-600',
  8: 'text-indigo-600',
  9: 'text-pink-600',
  10: 'text-yellow-600',
};

// XP thresholds for each level
const levelThresholds: Record<number, number> = {
  1: 0,
  2: 500,
  3: 1500,
  4: 3500,
  5: 7000,
  6: 12000,
  7: 20000,
  8: 32000,
  9: 50000,
  10: 75000,
};

// Calculate progress to next level
export function calculateLevelProgress(totalXp: number): { 
  currentLevel: number; 
  progress: number; 
  xpToNext: number;
  currentThreshold: number;
  nextThreshold: number;
  xpInLevel: number;
  xpNeeded: number;
} {
  let currentLevel = 1;
  for (let lvl = 10; lvl >= 1; lvl--) {
    if (totalXp >= levelThresholds[lvl]) {
      currentLevel = lvl;
      break;
    }
  }
  
  const nextLevel = Math.min(currentLevel + 1, 10);
  const currentThreshold = levelThresholds[currentLevel];
  const nextThreshold = levelThresholds[nextLevel];
  const xpInLevel = totalXp - currentThreshold;
  const xpNeeded = nextThreshold - currentThreshold;
  const progress = nextLevel > currentLevel ? Math.min((xpInLevel / xpNeeded) * 100, 100) : 100;
  
  return { 
    currentLevel, 
    progress, 
    xpToNext: nextThreshold - totalXp,
    currentThreshold,
    nextThreshold,
    xpInLevel,
    xpNeeded
  };
}

interface LevelProgressProps {
  totalXp: number;
  showDetails?: boolean;
  compact?: boolean;
  className?: string;
}

export default function LevelProgress({ 
  totalXp, 
  showDetails = true,
  compact = false,
  className = '' 
}: LevelProgressProps) {
  const { t } = useTranslation();
  
  const levelInfo = calculateLevelProgress(totalXp);
  const isMaxLevel = levelInfo.currentLevel >= 10;
  
  if (compact) {
    return (
      <div className={`bg-white dark:bg-gray-800 rounded-xl border border-gray-200 dark:border-gray-700 p-4 shadow-sm ${className}`}>
        <div className="flex items-center gap-3">
          <div className="w-12 h-12 rounded-full bg-gradient-to-br from-primary/20 to-teal-500/20 flex items-center justify-center">
            <Trophy className="h-6 w-6 text-primary" />
          </div>
          <div className="flex-1 min-w-0">
            <div className="flex items-center gap-2 mb-1">
              <span className={`font-bold ${levelColors[levelInfo.currentLevel]}`}>
                {t('leaderboard.level')} {levelInfo.currentLevel}
              </span>
              <span className="text-sm text-gray-500 dark:text-gray-400">
                {levelNames[levelInfo.currentLevel]}
              </span>
            </div>
            {!isMaxLevel ? (
              <>
                <div className="h-2 bg-gray-200 dark:bg-gray-700 rounded-full overflow-hidden">
                  <div 
                    className="h-full bg-gradient-to-r from-primary to-teal-500 rounded-full transition-all duration-500"
                    style={{ width: `${levelInfo.progress}%` }}
                  />
                </div>
                <p className="text-xs text-gray-500 dark:text-gray-400 mt-1">
                  {levelInfo.xpToNext.toLocaleString()} XP {t('levelProgress.toNext')}
                </p>
              </>
            ) : (
              <p className="text-xs text-amber-600 dark:text-amber-400 font-medium">
                🏆 {t('levelProgress.maxLevel')}
              </p>
            )}
          </div>
          <div className="text-right">
            <p className="text-xl font-bold text-gray-900 dark:text-white">
              {totalXp.toLocaleString()}
            </p>
            <p className="text-xs text-gray-500 dark:text-gray-400">XP</p>
          </div>
        </div>
      </div>
    );
  }
  
  return (
    <div className={`bg-white dark:bg-gray-800 rounded-xl border border-gray-200 dark:border-gray-700 p-6 shadow-sm ${className}`}>
      {/* Header */}
      <div className="flex items-center justify-between mb-4">
        <div className="flex items-center gap-3">
          <div className="w-14 h-14 rounded-full bg-gradient-to-br from-primary/20 to-teal-500/20 flex items-center justify-center">
            <Trophy className="h-7 w-7 text-primary" />
          </div>
          <div>
            <h3 className={`text-xl font-bold ${levelColors[levelInfo.currentLevel]}`}>
              {t('leaderboard.level')} {levelInfo.currentLevel} - {levelNames[levelInfo.currentLevel]}
            </h3>
            {showDetails && !isMaxLevel && (
              <p className="text-sm text-gray-500 dark:text-gray-400">
                {levelInfo.xpToNext.toLocaleString()} XP {t('levelProgress.toNext')}
              </p>
            )}
          </div>
        </div>
        <div className="text-right">
          <p className="text-2xl font-bold text-gray-900 dark:text-white">
            {totalXp.toLocaleString()}
          </p>
          <p className="text-sm text-gray-500 dark:text-gray-400">Total XP</p>
        </div>
      </div>
      
      {/* Progress Bar */}
      {!isMaxLevel ? (
        <div>
          <div className="flex justify-between text-xs text-gray-500 dark:text-gray-400 mb-2">
            <span>{levelInfo.currentThreshold.toLocaleString()} XP</span>
            <span>{levelInfo.nextThreshold.toLocaleString()} XP</span>
          </div>
          <div className="h-3 bg-gray-200 dark:bg-gray-700 rounded-full overflow-hidden">
            <div 
              className="h-full bg-gradient-to-r from-primary to-teal-500 rounded-full transition-all duration-500"
              style={{ width: `${levelInfo.progress}%` }}
            />
          </div>
          <div className="flex justify-between text-xs text-gray-500 dark:text-gray-400 mt-2">
            <span>{levelInfo.xpInLevel.toLocaleString()} / {levelInfo.xpNeeded.toLocaleString()} XP</span>
            <span>{Math.round(levelInfo.progress)}%</span>
          </div>
        </div>
      ) : (
        <div className="text-center py-2">
          <p className="text-amber-600 dark:text-amber-400 font-medium">
            🏆 {t('levelProgress.maxLevel')}
          </p>
        </div>
      )}
      
      {/* Level badges preview */}
      {showDetails && (
        <div className="mt-4 pt-4 border-t border-gray-200 dark:border-gray-700">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-1">
              {Object.keys(levelNames).map((lvl) => {
                const level = parseInt(lvl);
                const isCompleted = level <= levelInfo.currentLevel;
                const isCurrent = level === levelInfo.currentLevel;
                return (
                  <div 
                    key={level}
                    className={`w-6 h-6 rounded-full flex items-center justify-center text-xs font-medium transition-all ${
                      isCurrent 
                        ? 'bg-primary text-white ring-2 ring-primary ring-offset-2 dark:ring-offset-gray-800' 
                        : isCompleted 
                          ? 'bg-primary/20 text-primary' 
                          : 'bg-gray-200 dark:bg-gray-700 text-gray-400'
                    }`}
                    title={levelNames[level]}
                  >
                    {level}
                  </div>
                );
              })}
            </div>
          </div>
        </div>
      )}
    </div>
  );
}