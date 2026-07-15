import { useQuery } from '@tanstack/react-query';
import { Link } from 'react-router-dom';
import { careersApi, UserCareerGoal, Stage, Milestone } from '@/api';
import { useTranslation } from 'react-i18next';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';

// Calculate days since a date
function daysSince(dateString: string): number {
  const startDate = new Date(dateString);
  const now = new Date();
  const diffTime = Math.abs(now.getTime() - startDate.getTime());
  return Math.ceil(diffTime / (1000 * 60 * 60 * 24));
}

// Milestone status type
type MilestoneStatus = 'completed' | 'current' | 'locked';

// Get milestone status
function getMilestoneStatus(
  milestoneId: number,
  completedMilestones: number[],
  nextMilestoneId: number | null
): MilestoneStatus {
  if (completedMilestones.includes(milestoneId)) {
    return 'completed';
  }
  if (milestoneId === nextMilestoneId) {
    return 'current';
  }
  return 'locked';
}

// Status icon component
function StatusIcon({ status }: { status: MilestoneStatus }) {
  switch (status) {
    case 'completed':
      return <span className="text-green-500 text-lg">✅</span>;
    case 'current':
      return <span className="text-blue-500 text-lg">🔄</span>;
    case 'locked':
      return <span className="text-gray-400 text-lg">⚪</span>;
  }
}

// Milestone card with status
function MilestoneCard({ 
  milestone, 
  colorHex, 
  status,
  completedAt
}: { 
  milestone: Milestone; 
  colorHex: string; 
  status: MilestoneStatus;
  completedAt?: string;
}) {
  const statusStyles = {
    completed: 'bg-green-50 border-green-200',
    current: 'bg-blue-50 border-blue-200 ring-2 ring-blue-300',
    locked: 'bg-gray-50 dark:bg-gray-900 border-gray-200 dark:border-gray-700 opacity-60',
  };

  return (
    <div className={`flex items-start gap-3 p-3 rounded-lg border transition ${statusStyles[status]}`}>
      <div className="shrink-0 mt-0.5">
        <StatusIcon status={status} />
      </div>
      <div className="flex-1 min-w-0">
        <h4 className={`font-medium text-sm ${status === 'locked' ? 'text-gray-500' : 'text-gray-900'}`}>
          {milestone.title}
        </h4>
        {milestone.course && status !== 'locked' && (
          <Link 
            to={`/courses/${milestone.course.slug}`}
            className="text-xs text-teal-600 hover:underline mt-1 block"
          >
            📚 {milestone.course.title}
          </Link>
        )}
        {milestone.description && (
          <p className="text-xs text-gray-500 dark:text-gray-400 mt-1">{milestone.description}</p>
        )}
        {completedAt && (
          <p className="text-xs text-green-600 mt-1">
            Completed: {new Date(completedAt).toLocaleDateString()}
          </p>
        )}
      </div>
      <div className="text-right shrink-0">
        <span className={`text-xs font-medium ${status === 'locked' ? 'text-gray-400' : 'text-amber-600'}`}>
          +{milestone.xp_reward} XP
        </span>
      </div>
    </div>
  );
}

// Stage card with progress
function StageCard({ 
  stage, 
  colorHex, 
  isLast,
  completedMilestones,
  nextMilestoneId
}: { 
  stage: Stage; 
  colorHex: string; 
  isLast: boolean;
  completedMilestones: number[];
  nextMilestoneId: number | null;
}) {
  // Calculate stage progress
  const completedInStage = stage.milestones.filter(m => completedMilestones.includes(m.id)).length;
  const totalInStage = stage.milestones.length;
  const stageProgress = totalInStage > 0 ? (completedInStage / totalInStage) * 100 : 0;
  const isStageComplete = completedInStage === totalInStage;

  return (
    <div className="relative">
      {/* Connecting line */}
      {!isLast && (
        <div 
          className="absolute start-6 top-16 bottom-0 w-0.5"
          style={{ 
            height: 'calc(100% - 2rem)',
            backgroundColor: isStageComplete ? '#22c55e' : '#e5e7eb'
          }}
        />
      )}
      
      <div className="flex items-start gap-4">
        {/* Stage number circle */}
        <div 
          className={`w-12 h-12 rounded-full flex items-center justify-center text-white font-bold text-lg shrink-0 relative z-10 ${isStageComplete ? 'ring-4 ring-green-200' : ''}`}
          style={{ 
            backgroundColor: isStageComplete ? '#22c55e' : colorHex 
          }}
        >
          {isStageComplete ? '✓' : stage.position}
        </div>
        
        {/* Stage content */}
        <div className="flex-1 bg-white dark:bg-gray-800 rounded-xl border border-gray-200 dark:border-gray-700 shadow-sm overflow-hidden">
          {/* Stage header */}
          <div 
            className="px-4 py-3 border-b"
            style={{ backgroundColor: isStageComplete ? '#f0fdf4' : `${colorHex}10` }}
          >
            <div className="flex items-center justify-between">
              <h3 className="font-semibold text-gray-900 dark:text-white dark:text-white">{stage.title}</h3>
              <div className="flex items-center gap-2">
                <span className="text-xs text-gray-500 dark:text-gray-400 bg-white dark:bg-gray-800 px-2 py-1 rounded">
                  {stage.estimated_weeks} weeks
                </span>
                {isStageComplete && (
                  <Badge className="bg-green-100 text-green-800 border-green-200">
                    Complete
                  </Badge>
                )}
              </div>
            </div>
            <p className="text-sm text-gray-600 dark:text-gray-300 mt-1">{stage.description}</p>
            
            {/* Stage progress bar */}
            <div className="mt-2">
              <div className="flex justify-between text-xs text-gray-500 dark:text-gray-400 mb-1">
                <span>{completedInStage}/{totalInStage} milestones</span>
                <span>{Math.round(stageProgress)}%</span>
              </div>
              <div className="h-1.5 bg-gray-200 rounded-full overflow-hidden">
                <div 
                  className="h-full bg-green-500 rounded-full transition-all duration-300"
                  style={{ width: `${stageProgress}%` }}
                />
              </div>
            </div>
          </div>
          
          {/* Milestones */}
          <div className="p-4 space-y-3">
            {stage.milestones.map(milestone => {
              const status = getMilestoneStatus(milestone.id, completedMilestones, nextMilestoneId);
              return (
                <MilestoneCard 
                  key={milestone.id} 
                  milestone={milestone} 
                  colorHex={colorHex}
                  status={status}
                />
              );
            })}
          </div>
        </div>
      </div>
    </div>
  );
}

// Empty state component
function EmptyState() {
  return (
    <div className="container mx-auto px-4 py-16">
      <div className="max-w-md mx-auto text-center">
        <div className="w-24 h-24 bg-gray-100 dark:bg-gray-800 rounded-full flex items-center justify-center mx-auto mb-6">
          <span className="text-4xl">🗺️</span>
        </div>
        <h2 className="text-2xl font-bold text-gray-900 dark:text-white mb-2">No Career Path Selected</h2>
        <p className="text-gray-600 dark:text-gray-300 mb-6">
          You haven't selected a career path yet. Explore our career paths to find the perfect learning journey for you.
        </p>
        <Link to="/careers">
          <Button size="lg" className="px-8">
            Explore Career Paths
          </Button>
        </Link>
      </div>
    </div>
  );
}

// Loading skeleton
function LoadingSkeleton() {
  return (
    <div className="container mx-auto px-4 py-8">
      <div className="animate-pulse">
        <div className="h-8 bg-gray-200 rounded w-1/3 mb-4" />
        <div className="h-4 bg-gray-200 rounded w-1/2 mb-8" />
        <div className="grid grid-cols-1 md:grid-cols-4 gap-4 mb-8">
          {[1, 2, 3, 4].map(i => (
            <div key={i} className="h-24 bg-gray-200 rounded-xl" />
          ))}
        </div>
        <div className="space-y-6">
          {[1, 2, 3].map(i => (
            <div key={i} className="h-48 bg-gray-200 rounded-xl" />
          ))}
        </div>
      </div>
    </div>
  );
}

export default function MyCareerPath() {
  const { i18n } = useTranslation();
  const isAr = i18n.language === 'ar';
  const { data, isLoading, error } = useQuery({
    queryKey: ['my-career-path'],
    queryFn: () => careersApi.fetchMyPath(),
  });

  // Handle empty state (no career path selected)
  if (!isLoading && (error || !data?.data)) {
    return <EmptyState />;
  }

  if (isLoading) {
    return <LoadingSkeleton />;
  }

  const userPath: UserCareerGoal = data!.data;

  // Handle case where user has no career path
  if (!userPath.career_goal) {
    return <EmptyState />;
  }

  const { career_goal, progress_percentage, started_at, completed_milestones, current_stage, next_milestone, xp_earned, estimated_days_remaining, roadmap } = userPath;
  const daysSinceStart = daysSince(started_at);
  const totalMilestones = roadmap.stages.reduce((acc, stage) => acc + stage.milestones.length, 0);

  return (
    <div className="container mx-auto px-4 py-8">
      {/* Header */}
      <div className="mb-8">
        <h1 className="text-3xl font-bold text-gray-900 dark:text-white dark:text-white" dir={isAr ? 'rtl' : 'ltr'}>My Career Path</h1>
        
        {/* Career Goal Header Card */}
        <div 
          className="mt-4 rounded-xl p-6 border"
          style={{ backgroundColor: `${career_goal.color_hex}10`, borderColor: `${career_goal.color_hex}30` }}
        >
          <div className="flex flex-col md:flex-row md:items-center gap-4">
            {/* Icon and Title */}
            <div className="flex items-center gap-4">
              <div 
                className="w-16 h-16 rounded-xl flex items-center justify-center text-4xl"
                style={{ backgroundColor: `${career_goal.color_hex}20` }}
              >
                {career_goal.icon}
              </div>
              <div>
                <h2 className="text-2xl font-bold" style={{ color: career_goal.color_hex }}>
                  {career_goal.title}
                </h2>
                <p className="text-gray-600 dark:text-gray-300 text-sm mt-1">
                  Started {daysSinceStart} day{daysSinceStart !== 1 ? 's' : ''} ago
                </p>
              </div>
            </div>
            
            {/* Progress Bar */}
            <div className="flex-1 md:ml-8">
              <div className="flex justify-between text-sm mb-2">
                <span className="font-medium text-gray-700 dark:text-gray-200 dark:text-gray-200">Overall Progress</span>
                <span className="font-bold" style={{ color: career_goal.color_hex }}>
                  {progress_percentage.toFixed(1)}%
                </span>
              </div>
              <div className="h-3 bg-gray-200 rounded-full overflow-hidden">
                <div 
                  className="h-full rounded-full transition-all duration-500"
                  style={{ 
                    width: `${progress_percentage}%`,
                    backgroundColor: career_goal.color_hex 
                  }}
                />
              </div>
            </div>
          </div>
        </div>
      </div>

      {/* Progress Overview Cards */}
      <div className="grid grid-cols-2 md:grid-cols-4 gap-4 mb-8">
        <Card>
          <CardContent className="pt-6 text-center">
            <div className="text-3xl font-bold text-green-600">
              {completed_milestones.length}
            </div>
            <div className="text-sm text-gray-500 dark:text-gray-400 mt-1">
              of {totalMilestones} Milestones
            </div>
            <div className="text-xs text-gray-400 mt-1">Completed</div>
          </CardContent>
        </Card>
        
        <Card>
          <CardContent className="pt-6 text-center">
            <div className="text-3xl font-bold" style={{ color: career_goal.color_hex }}>
              {current_stage ? `Stage ${current_stage.position}` : '—'}
            </div>
            <div className="text-sm text-gray-500 dark:text-gray-400 mt-1">
              {current_stage?.title || 'Not Started'}
            </div>
            <div className="text-xs text-gray-400 mt-1">Current Stage</div>
          </CardContent>
        </Card>
        
        <Card>
          <CardContent className="pt-6 text-center">
            <div className="text-3xl font-bold text-amber-600">
              {xp_earned.toLocaleString()}
            </div>
            <div className="text-sm text-gray-500 dark:text-gray-400 mt-1">XP Earned</div>
            <div className="text-xs text-gray-400 mt-1">From This Path</div>
          </CardContent>
        </Card>
        
        <Card>
          <CardContent className="pt-6 text-center">
            <div className="text-3xl font-bold text-blue-600">
              {estimated_days_remaining > 0 ? estimated_days_remaining : '—'}
            </div>
            <div className="text-sm text-gray-500 dark:text-gray-400 mt-1">
              {estimated_days_remaining > 0 ? 'Days Remaining' : 'Complete!'}
            </div>
            <div className="text-xs text-gray-400 mt-1">Estimated</div>
          </CardContent>
        </Card>
      </div>

      {/* Next Steps Section */}
      {next_milestone && (
        <Card className="mb-8 border-blue-200 bg-blue-50">
          <CardHeader className="pb-2">
            <CardTitle className="text-lg flex items-center gap-2">
              <span>🎯</span> Next Step
            </CardTitle>
          </CardHeader>
          <CardContent>
            <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
              <div>
                <h3 className="font-semibold text-gray-900 dark:text-white dark:text-white">{next_milestone.title}</h3>
                {next_milestone.course && (
                  <p className="text-sm text-gray-600 dark:text-gray-300 mt-1">
                    Course: {next_milestone.course.title}
                  </p>
                )}
              </div>
              <div className="flex gap-2">
                {next_milestone.course && (
                  <Link to={`/courses/${next_milestone.course.slug}`}>
                    <Button>
                      Continue Learning
                    </Button>
                  </Link>
                )}
                <Link to={`/careers/${career_goal.slug}`}>
                  <Button variant="outline">
                    View Full Roadmap
                  </Button>
                </Link>
              </div>
            </div>
          </CardContent>
        </Card>
      )}

      {/* Roadmap Progress Timeline */}
      <div className="mb-8">
        <h2 className="text-xl font-semibold text-gray-900 dark:text-white mb-6" dir={isAr ? 'rtl' : 'ltr'}>Learning Roadmap</h2>
        <div className="space-y-6">
          {roadmap.stages.map((stage, index) => (
            <StageCard 
              key={stage.id} 
              stage={stage} 
              colorHex={career_goal.color_hex}
              isLast={index === roadmap.stages.length - 1}
              completedMilestones={completed_milestones}
              nextMilestoneId={next_milestone?.id || null}
            />
          ))}
        </div>
      </div>

      {/* Completion Message */}
      {progress_percentage >= 100 && (
        <Card className="border-green-200 bg-green-50">
          <CardContent className="pt-6 text-center">
            <div className="text-5xl mb-4">🎉</div>
            <h3 className="text-xl font-bold text-green-800 mb-2" dir={isAr ? 'rtl' : 'ltr'}>
              Congratulations! Career Path Complete!
            </h3>
            <p className="text-green-700 mb-4" dir={isAr ? 'rtl' : 'ltr'}>
              You've successfully completed all milestones in your {career_goal.title} career path!
            </p>
            <Link to="/careers">
              <Button>
                Explore New Career Paths
              </Button>
            </Link>
          </CardContent>
        </Card>
      )}
    </div>
  );
}