import { useQuery } from '@tanstack/react-query';
import { Link, useSearchParams } from 'react-router-dom';
import { careersApi, CareerGoal } from '@/api';
import { useTranslation } from 'react-i18next';
import SEO from '@/components/SEO';

const difficultyColors: Record<string, string> = {
  beginner: 'bg-green-100 text-green-800 border-green-200',
  intermediate: 'bg-blue-100 text-blue-800 border-blue-200',
  advanced: 'bg-purple-100 text-purple-800 border-purple-200',
};

const demandColors: Record<string, string> = {
  low: 'text-gray-500',
  medium: 'text-yellow-600',
  high: 'text-green-600',
};

function CareerCard({ goal }: { goal: CareerGoal }) {
  return (
    <Link to={`/careers/${goal.slug}`} className="group block">
      <div 
        className="bg-white dark:bg-gray-800 rounded-xl border border-gray-200 dark:border-gray-700 overflow-hidden shadow-sm hover:shadow-lg transition-all duration-300 hover:-translate-y-1 h-full"
        style={{ borderTopColor: goal.color_hex, borderTopWidth: '4px' }}
      >
        <div className="p-6">
          {/* Icon and Title */}
          <div className="flex items-start gap-4 mb-4">
            <div 
              className="w-14 h-14 rounded-xl flex items-center justify-center text-3xl shrink-0"
              style={{ backgroundColor: `${goal.color_hex}15` }}
            >
              {goal.icon}
            </div>
            <div className="flex-1 min-w-0">
              <h3 className="font-semibold text-gray-900 dark:text-white text-lg group-hover:text-teal-700 transition line-clamp-1">
                {goal.title}
              </h3>
              <p className="text-sm text-gray-500 dark:text-gray-400 line-clamp-2 mt-1">
                {goal.description}
              </p>
            </div>
          </div>

          {/* Badges */}
          <div className="flex flex-wrap gap-2 mb-4">
            <span className={`text-xs font-medium px-2.5 py-1 rounded-full border ${difficultyColors[goal.difficulty_level]}`}>
              {goal.difficulty_level}
            </span>
            <span className="text-xs font-medium px-2.5 py-1 rounded-full bg-gray-100 dark:bg-gray-800 text-gray-700 dark:text-gray-200 border border-gray-200 dark:border-gray-700 dark:border-gray-700">
              {goal.avg_timeline_months} months
            </span>
            <span className={`text-xs font-medium px-2.5 py-1 rounded-full bg-gray-100 dark:bg-gray-800 border border-gray-200 dark:border-gray-700 ${demandColors[goal.demand_level]}`}>
              {goal.demand_level} demand
            </span>
          </div>

          {/* Skills */}
          <div className="mb-4">
            <p className="text-xs text-gray-500 dark:text-gray-400 mb-1">Key Skills:</p>
            <div className="flex flex-wrap gap-1">
              {goal.skills_required.slice(0, 4).map((skill, idx) => (
                <span key={idx} className="text-xs bg-gray-50 dark:bg-gray-900 text-gray-600 dark:text-gray-300 px-2 py-0.5 rounded">
                  {skill}
                </span>
              ))}
              {goal.skills_required.length > 4 && (
                <span className="text-xs text-gray-400">+{goal.skills_required.length - 4} more</span>
              )}
            </div>
          </div>

          {/* Salary */}
          <div className="pt-4 border-t border-gray-100 flex items-center justify-between">
            <span className="text-sm text-gray-500 dark:text-gray-400 dark:text-gray-400">Salary Range</span>
            <span className="font-semibold text-teal-700">{goal.salary_range}</span>
          </div>
        </div>
      </div>
    </Link>
  );
}

export default function CareerPaths() {
  const { i18n } = useTranslation();
  const isAr = i18n.language === 'ar';
  const [searchParams, setSearchParams] = useSearchParams();
  const difficulty = searchParams.get('difficulty') || '';

  const { data, isLoading } = useQuery({
    queryKey: ['career-goals'],
    queryFn: () => careersApi.fetchGoals(),
  });

  const goals = data?.data || [];

  const filteredGoals = difficulty 
    ? goals.filter(g => g.difficulty_level === difficulty)
    : goals;

  const updateFilter = (key: string, value: string) => {
    const p = new URLSearchParams(searchParams);
    if (value) p.set(key, value);
    else p.delete(key);
    setSearchParams(p);
  };

  return (
    <div className="container mx-auto px-4 py-8">
      <SEO
        title="Career Paths"
        description="Explore career opportunities and find your path to success. Discover roles in tech, business, marketing, and more with personalized learning roadmaps."
        url="/careers"
      />
      {/* Header */}
      <div className="mb-8">
        <h1 className="text-3xl font-bold text-gray-900 dark:text-white mb-2" dir={isAr ? 'rtl' : 'ltr'}>Career Paths</h1>
        <p className="text-gray-600 dark:text-gray-300 dark:text-gray-300" dir={isAr ? 'rtl' : 'ltr'}>Explore career opportunities and find your path to success</p>
      </div>

      {/* Filters */}
      <div className="flex flex-wrap gap-2 mb-8">
        <button
          onClick={() => updateFilter('difficulty', '')}
          className={`px-4 py-2 rounded-lg text-sm font-medium transition ${
            !difficulty 
              ? 'bg-teal-600 text-white' 
              : 'bg-gray-100 dark:bg-gray-800 text-gray-700 dark:text-gray-200 hover:bg-gray-200'
          }`}
        >
          All
        </button>
        {['beginner', 'intermediate', 'advanced'].map(d => (
          <button
            key={d}
            onClick={() => updateFilter('difficulty', difficulty === d ? '' : d)}
            className={`px-4 py-2 rounded-lg text-sm font-medium transition capitalize ${
              difficulty === d 
                ? 'bg-teal-600 text-white' 
                : 'bg-gray-100 dark:bg-gray-800 text-gray-700 dark:text-gray-200 hover:bg-gray-200'
            }`}
          >
            {d}
          </button>
        ))}
      </div>

      {/* Results count */}
      <p className="text-sm text-gray-500 dark:text-gray-400 mb-6">
        Showing {filteredGoals.length} career {filteredGoals.length === 1 ? 'path' : 'paths'}
      </p>

      {/* Grid */}
      {isLoading ? (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
          {[1, 2, 3, 4, 5, 6].map(i => (
            <div key={i} className="bg-gray-100 dark:bg-gray-800 rounded-xl h-80 animate-pulse" />
          ))}
        </div>
      ) : filteredGoals.length === 0 ? (
        <div className="text-center py-16">
          <p className="text-gray-500 dark:text-gray-400 text-lg" dir={isAr ? 'rtl' : 'ltr'}>No career paths found</p>
          <p className="text-gray-400 text-sm mt-2" dir={isAr ? 'rtl' : 'ltr'}>Try adjusting your filters</p>
        </div>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
          {filteredGoals.map(goal => (
            <CareerCard key={goal.id} goal={goal} />
          ))}
        </div>
      )}
    </div>
  );
}