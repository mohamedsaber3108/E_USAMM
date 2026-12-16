import { useQuery } from '@tanstack/react-query';
import { Link } from 'react-router-dom';
import { careersApi, UserCareerGoal, Stage, Milestone } from '@/api';
import { useTranslation } from 'react-i18next';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { contrastText } from '@/lib/contrastText';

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
      return <span className="text-success text-lg">✅</span>;
    case 'current':
      return <span className="text-info text-lg">🔄</span>;
    case 'locked':
      return <span className="text-muted-foreground text-lg">⚪</span>;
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
  const { t } = useTranslation();
  const statusStyles = {
    completed: 'bg-success/10 border-success/30',
    current: 'bg-info/10 border-info/30 ring-2 ring-info/40',
    locked: 'bg-muted/50 border-border opacity-60',
  };

  return (
    <div className={`flex items-start gap-3 p-3 rounded-lg border transition ${statusStyles[status]}`}>
      <div className="shrink-0 mt-0.5">
        <StatusIcon status={status} />
      </div>
      <div className="flex-1 min-w-0">
        <h4 className={`font-medium text-sm ${status === 'locked' ? 'text-muted-foreground' : 'text-foreground'}`}>
          {milestone.title}
        </h4>
        {milestone.course && status !== 'locked' && (
          <Link 
            to={`/courses/${milestone.course.slug}`}
            className="text-xs text-primary hover:underline mt-1 block focus-ring rounded"
          >
            📚 {milestone.course.title}
          </Link>
        )}
        {milestone.description && (
          <p className="text-xs text-muted-foreground mt-1">{milestone.description}</p>
        )}
        {completedAt && (
          <p className="text-xs text-success mt-1">
            {t('myCareerPath.completedOn', { date: new Date(completedAt).toLocaleDateString() })}
          </p>
        )}
      </div>
      <div className="text-end shrink-0">
        <span className={`text-xs font-medium ${status === 'locked' ? 'text-muted-foreground' : 'text-warning'}`}>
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
  const { t } = useTranslation();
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
          className={`absolute start-6 top-16 bottom-0 w-0.5 ${isStageComplete ? 'bg-success' : 'bg-border'}`}
          style={{ height: 'calc(100% - 2rem)' }}
        />
      )}
      
      <div className="flex items-start gap-4">
        {/* Stage number circle (uses the career's brand color for the in-progress state) */}
        <div 
          className={`w-12 h-12 rounded-full flex items-center justify-center font-bold text-lg shrink-0 relative z-10 ${isStageComplete ? 'bg-success text-black ring-4 ring-success/20' : ''}`}
          style={isStageComplete ? undefined : { backgroundColor: colorHex, color: contrastText(colorHex) }}
        >
          {isStageComplete ? '✓' : stage.position}
        </div>
        
        {/* Stage content */}
        <div className="flex-1 bg-card rounded-xl border border-border shadow-sm overflow-hidden">
          {/* Stage header */}
          <div
            className={`px-4 py-3 border-b border-border ${isStageComplete ? 'bg-success/10' : 'bg-muted/40'}`}
          >
            <div className="flex items-center justify-between">
              <h3 className="font-semibold text-foreground">{stage.title}</h3>
              <div className="flex items-center gap-2">
                <span className="text-xs text-muted-foreground bg-card px-2 py-1 rounded border border-border">
                  {t('myCareerPath.weeks', { count: stage.estimated_weeks })}
                </span>
                {isStageComplete && (
                  <Badge className="bg-success/15 text-success border-success/30">
                    {t('myCareerPath.complete')}
                  </Badge>
                )}
              </div>
            </div>
            <p className="text-sm text-muted-foreground mt-1">{stage.description}</p>
            
            {/* Stage progress bar */}
            <div className="mt-2">
              <div className="flex justify-between text-xs text-muted-foreground mb-1">
                <span>{t('myCareerPath.milestonesCount', { done: completedInStage, total: totalInStage })}</span>
                <span>{Math.round(stageProgress)}%</span>
              </div>
              <div className="h-1.5 bg-muted rounded-full overflow-hidden">
                <div 
                  className="h-full bg-success rounded-full transition-all duration-300"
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
  const { t } = useTranslation();
  return (
    <div className="container mx-auto px-4 py-16">
      <div className="max-w-md mx-auto text-center">
        <div className="w-24 h-24 bg-muted rounded-full flex items-center justify-center mx-auto mb-6">
          <span className="text-4xl">🗺️</span>
        </div>
        <h2 className="heading-sm text-foreground mb-2">{t('myCareerPath.emptyTitle')}</h2>
        <p className="text-muted-foreground mb-6">
          {t('myCareerPath.emptyBody')}
        </p>
        <Link to="/careers">
          <Button size="lg" className="px-8">
            {t('myCareerPath.explore')}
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
        <div className="h-8 bg-muted rounded w-1/3 mb-4" />
        <div className="h-4 bg-muted rounded w-1/2 mb-8" />
        <div className="grid grid-cols-1 md:grid-cols-4 gap-4 mb-8">
          {[1, 2, 3, 4].map(i => (
            <div key={i} className="h-24 bg-muted rounded-xl" />
          ))}
        </div>
        <div className="space-y-6">
          {[1, 2, 3].map(i => (
            <div key={i} className="h-48 bg-muted rounded-xl" />
          ))}
        </div>
      </div>
    </div>
  );
}

export default function MyCareerPath() {
  const { t, i18n } = useTranslation();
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
        <h1 className="heading-md text-foreground">{t('myCareerPath.title')}</h1>
        
        {/* Career Goal Header Card — brand-colored tint from the career's own color */}
        <div 
          className="mt-4 rounded-xl p-6 border border-border bg-card"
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
                <p className="text-muted-foreground text-sm mt-1">
                  {t('myCareerPath.startedAgo', { count: daysSinceStart })}
                </p>
              </div>
            </div>
            
            {/* Progress Bar */}
            <div className="flex-1 md:ms-8">
              <div className="flex justify-between text-sm mb-2">
                <span className="font-medium text-foreground">{t('myCareerPath.overallProgress')}</span>
                <span className="font-bold" style={{ color: career_goal.color_hex }}>
                  {progress_percentage.toFixed(1)}%
                </span>
              </div>
              <div className="h-3 bg-muted rounded-full overflow-hidden">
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
            <div className="text-3xl font-bold text-success">
              {completed_milestones.length}
            </div>
            <div className="text-sm text-muted-foreground mt-1">
              {t('myCareerPath.ofMilestones', { total: totalMilestones })}
            </div>
            <div className="text-xs text-muted-foreground/70 mt-1">{t('myCareerPath.completedLabel')}</div>
          </CardContent>
        </Card>
        
        <Card>
          <CardContent className="pt-6 text-center">
            <div className="text-3xl font-bold" style={{ color: career_goal.color_hex }}>
              {current_stage ? t('myCareerPath.stageN', { n: current_stage.position }) : '—'}
            </div>
            <div className="text-sm text-muted-foreground mt-1">
              {current_stage?.title || t('myCareerPath.notStarted')}
            </div>
            <div className="text-xs text-muted-foreground/70 mt-1">{t('myCareerPath.currentStage')}</div>
          </CardContent>
        </Card>
        
        <Card>
          <CardContent className="pt-6 text-center">
            <div className="text-3xl font-bold text-warning">
              {xp_earned.toLocaleString()}
            </div>
            <div className="text-sm text-muted-foreground mt-1">{t('myCareerPath.xpEarned')}</div>
            <div className="text-xs text-muted-foreground/70 mt-1">{t('myCareerPath.fromThisPath')}</div>
          </CardContent>
        </Card>
        
        <Card>
          <CardContent className="pt-6 text-center">
            <div className="text-3xl font-bold text-info">
              {estimated_days_remaining > 0 ? estimated_days_remaining : '—'}
            </div>
            <div className="text-sm text-muted-foreground mt-1">
              {estimated_days_remaining > 0 ? t('myCareerPath.daysRemaining') : t('myCareerPath.completeBang')}
            </div>
            <div className="text-xs text-muted-foreground/70 mt-1">{t('myCareerPath.estimated')}</div>
          </CardContent>
        </Card>
      </div>

      {/* Next Steps Section */}
      {next_milestone && (
        <Card className="mb-8 border-info/30 bg-info/10">
          <CardHeader className="pb-2">
            <CardTitle className="text-lg flex items-center gap-2">
              <span>🎯</span> {t('myCareerPath.nextStep')}
            </CardTitle>
          </CardHeader>
          <CardContent>
            <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
              <div>
                <h3 className="font-semibold text-foreground">{next_milestone.title}</h3>
                {next_milestone.course && (
                  <p className="text-sm text-muted-foreground mt-1">
                    {t('myCareerPath.course', { title: next_milestone.course.title })}
                  </p>
                )}
              </div>
              <div className="flex gap-2">
                {next_milestone.course && (
                  <Link to={`/courses/${next_milestone.course.slug}`}>
                    <Button>
                      {t('myCareerPath.continueLearning')}
                    </Button>
                  </Link>
                )}
                <Link to={`/careers/${career_goal.slug}`}>
                  <Button variant="outline">
                    {t('myCareerPath.viewRoadmap')}
                  </Button>
                </Link>
              </div>
            </div>
          </CardContent>
        </Card>
      )}

      {/* Roadmap Progress Timeline */}
      <div className="mb-8">
        <h2 className="text-xl font-semibold text-foreground mb-6">{t('myCareerPath.learningRoadmap')}</h2>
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
        <Card className="border-success/30 bg-success/10">
          <CardContent className="pt-6 text-center">
            <div className="text-5xl mb-4">🎉</div>
            <h3 className="text-xl font-bold text-success mb-2">
              {t('myCareerPath.congratsTitle')}
            </h3>
            <p className="text-success/90 mb-4">
              {t('myCareerPath.congratsBody', { title: career_goal.title })}
            </p>
            <Link to="/careers">
              <Button>
                {t('myCareerPath.exploreNew')}
              </Button>
            </Link>
          </CardContent>
        </Card>
      )}
    </div>
  );
}