import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { useParams, useNavigate, Link } from 'react-router-dom';
import { careersApi, Roadmap, Stage, Milestone } from '@/api';
import { Button } from '@/components/ui/button';
import { useState } from 'react';
import SEO from '@/components/SEO';

const difficultyColors: Record<string, string> = {
  beginner: 'bg-green-100 text-green-800 border-green-200',
  intermediate: 'bg-blue-100 text-blue-800 border-blue-200',
  advanced: 'bg-purple-100 text-purple-800 border-purple-200',
};

function MilestoneCard({ milestone, colorHex }: { milestone: Milestone; colorHex: string }) {
  return (
    <div className="flex items-start gap-3 p-3 bg-gray-50 dark:bg-gray-900 rounded-lg hover:bg-gray-100 dark:bg-gray-800 transition">
      <div 
        className="w-8 h-8 rounded-full flex items-center justify-center text-sm font-medium shrink-0"
        style={{ backgroundColor: `${colorHex}20`, color: colorHex }}
      >
        {milestone.position}
      </div>
      <div className="flex-1 min-w-0">
        <h4 className="font-medium text-gray-900 dark:text-white text-sm">{milestone.title}</h4>
        {milestone.course && (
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
      </div>
      <div className="text-right shrink-0">
        <span className="text-xs font-medium text-amber-600">+{milestone.xp_reward} XP</span>
        {milestone.is_completed && (
          <span className="block text-xs text-green-600 mt-1">✓ Done</span>
        )}
      </div>
    </div>
  );
}

function StageCard({ stage, colorHex, isLast }: { stage: Stage; colorHex: string; isLast: boolean }) {
  return (
    <div className="relative">
      {/* Connecting line */}
      {!isLast && (
        <div 
          className="absolute start-6 top-16 bottom-0 w-0.5 bg-gray-200"
          style={{ height: 'calc(100% - 2rem)' }}
        />
      )}
      
      <div className="flex items-start gap-4">
        {/* Stage number circle */}
        <div 
          className="w-12 h-12 rounded-full flex items-center justify-center text-white font-bold text-lg shrink-0 relative z-10"
          style={{ backgroundColor: colorHex }}
        >
          {stage.position}
        </div>
        
        {/* Stage content */}
        <div className="flex-1 bg-white dark:bg-gray-800 rounded-xl border border-gray-200 dark:border-gray-700 shadow-sm overflow-hidden">
          {/* Stage header */}
          <div 
            className="px-4 py-3 border-b"
            style={{ backgroundColor: `${colorHex}10` }}
          >
            <div className="flex items-center justify-between">
              <h3 className="font-semibold text-gray-900 dark:text-white dark:text-white">{stage.title}</h3>
              <span className="text-xs text-gray-500 dark:text-gray-400 bg-white dark:bg-gray-800 px-2 py-1 rounded">
                {stage.estimated_weeks} weeks
              </span>
            </div>
            <p className="text-sm text-gray-600 dark:text-gray-300 mt-1">{stage.description}</p>
          </div>
          
          {/* Milestones */}
          <div className="p-4 space-y-3">
            {stage.milestones.map(milestone => (
              <MilestoneCard key={milestone.id} milestone={milestone} colorHex={colorHex} />
            ))}
          </div>
        </div>
      </div>
    </div>
  );
}

export default function RoadmapDetail() {
  const { slug } = useParams<{ slug: string }>();
  const navigate = useNavigate();
  const queryClient = useQueryClient();
  const [isSelecting, setIsSelecting] = useState(false);

  const { data, isLoading, error } = useQuery({
    queryKey: ['roadmap', slug],
    queryFn: () => careersApi.fetchRoadmap(slug!),
    enabled: !!slug,
  });

  const selectMutation = useMutation({
    mutationFn: () => careersApi.selectPath(slug!),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['roadmap', slug] });
      navigate('/my-learning');
    },
    onError: (error) => {
      console.error('Failed to select path:', error);
      setIsSelecting(false);
    },
  });

  const roadmap = data?.data;

  const handleSelectPath = () => {
    setIsSelecting(true);
    selectMutation.mutate();
  };

  if (isLoading) {
    return (
      <div className="container mx-auto px-4 py-8">
        <div className="animate-pulse">
          <div className="h-8 bg-gray-200 rounded w-1/3 mb-4" />
          <div className="h-4 bg-gray-200 rounded w-1/2 mb-8" />
          <div className="space-y-6">
            {[1, 2, 3].map(i => (
              <div key={i} className="h-48 bg-gray-200 rounded-xl" />
            ))}
          </div>
        </div>
      </div>
    );
  }

  if (error || !roadmap) {
    return (
      <div className="container mx-auto px-4 py-8">
        <div className="text-center py-16">
          <p className="text-gray-500 dark:text-gray-400 text-lg">Roadmap not found</p>
          <Button onClick={() => navigate('/careers')} className="mt-4">
            Back to Career Paths
          </Button>
        </div>
      </div>
    );
  }

  return (
    <div className="container mx-auto px-4 py-8">
      <SEO
        title={`${roadmap.title} Career Path`}
        description={roadmap.description}
        url={`/careers/${slug}`}
      />
      {/* Header */}
      <div className="mb-8">
        <Link to="/careers" className="text-sm text-gray-500 dark:text-gray-400 hover:text-gray-700 dark:text-gray-200 mb-2 inline-block">
          ← Back to Career Paths
        </Link>
        
        <div className="flex items-start gap-4 mt-4">
          <div 
            className="w-16 h-16 rounded-xl flex items-center justify-center text-4xl shrink-0"
            style={{ backgroundColor: `${roadmap.color_hex}15` }}
          >
            {roadmap.icon}
          </div>
          <div className="flex-1">
            <h1 className="text-3xl font-bold text-gray-900 dark:text-white dark:text-white">{roadmap.title}</h1>
            <p className="text-gray-600 dark:text-gray-300 mt-1">{roadmap.description}</p>
            <div className="flex flex-wrap gap-2 mt-3">
              <span className={`text-xs font-medium px-2.5 py-1 rounded-full border ${difficultyColors[roadmap.difficulty_level]}`}>
                {roadmap.difficulty_level}
              </span>
            </div>
          </div>
        </div>
      </div>

      {/* Stats Bar */}
      <div className="grid grid-cols-2 md:grid-cols-4 gap-4 mb-8">
        <div className="bg-white dark:bg-gray-800 rounded-xl border border-gray-200 dark:border-gray-700 p-4 text-center">
          <p className="text-2xl font-bold" style={{ color: roadmap.color_hex }}>{roadmap.total_stages}</p>
          <p className="text-sm text-gray-500 dark:text-gray-400 dark:text-gray-400">Stages</p>
        </div>
        <div className="bg-white dark:bg-gray-800 rounded-xl border border-gray-200 dark:border-gray-700 p-4 text-center">
          <p className="text-2xl font-bold" style={{ color: roadmap.color_hex }}>{roadmap.total_milestones}</p>
          <p className="text-sm text-gray-500 dark:text-gray-400 dark:text-gray-400">Milestones</p>
        </div>
        <div className="bg-white dark:bg-gray-800 rounded-xl border border-gray-200 dark:border-gray-700 p-4 text-center">
          <p className="text-2xl font-bold" style={{ color: roadmap.color_hex }}>{roadmap.total_estimated_hours}</p>
          <p className="text-sm text-gray-500 dark:text-gray-400 dark:text-gray-400">Hours</p>
        </div>
        <div className="bg-white dark:bg-gray-800 rounded-xl border border-gray-200 dark:border-gray-700 p-4 text-center">
          <p className="text-2xl font-bold text-amber-600">{roadmap.total_xp.toLocaleString()}</p>
          <p className="text-sm text-gray-500 dark:text-gray-400 dark:text-gray-400">XP Potential</p>
        </div>
      </div>

      {/* Timeline */}
      <div className="mb-8">
        <h2 className="text-xl font-semibold text-gray-900 dark:text-white mb-6">Learning Roadmap</h2>
        <div className="space-y-6">
          {roadmap.stages.map((stage, index) => (
            <StageCard 
              key={stage.id} 
              stage={stage} 
              colorHex={roadmap.color_hex}
              isLast={index === roadmap.stages.length - 1}
            />
          ))}
        </div>
      </div>

      {/* Action Section */}
      <div className="bg-white dark:bg-gray-800 rounded-xl border border-gray-200 dark:border-gray-700 p-6 text-center">
        <h3 className="text-lg font-semibold text-gray-900 dark:text-white mb-2">Ready to start this journey?</h3>
        <p className="text-gray-600 dark:text-gray-300 mb-4">Select this career path to track your progress and unlock personalized recommendations.</p>
        <Button 
          onClick={handleSelectPath}
          disabled={isSelecting}
          className="px-8 py-3 text-lg"
          style={{ backgroundColor: roadmap.color_hex }}
        >
          {isSelecting ? 'Selecting...' : 'Select This Career Path'}
        </Button>
      </div>
    </div>
  );
}