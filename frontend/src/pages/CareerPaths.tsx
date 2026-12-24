import { useQuery } from '@tanstack/react-query';
import QueryErrorState from '@/components/QueryErrorState';
import { Link, useSearchParams } from 'react-router-dom';
import { careersApi, CareerGoal } from '@/api';
import { useTranslation } from 'react-i18next';
import SEO from '@/components/SEO';
import { SkeletonGrid, CareerCardSkeleton } from '@/components/LoadingSkeletons';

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
  const { t } = useTranslation();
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
              {t(`careerPaths.difficulty.${goal.difficulty_level}`)}
            </span>
            <span className="text-xs font-medium px-2.5 py-1 rounded-full bg-gray-100 dark:bg-gray-800 text-gray-700 dark:text-gray-200 border border-gray-200 dark:border-gray-700">
              {goal.avg_timeline_months} {t('careerPaths.months')}
            </span>
            <span className={`text-xs font-medium px-2.5 py-1 rounded-full bg-gray-100 dark:bg-gray-800 border border-gray-200 dark:border-gray-700 ${demandColors[goal.demand_level]}`}>
              {t(`careerPaths.demand.${goal.demand_level}`)}
            </span>
          </div>

          {/* Skills */}
          <div className="mb-4">
            <p className="text-xs text-gray-500 dark:text-gray-400 mb-1">{t('careerPaths.keySkills')}</p>
            <div className="flex flex-wrap gap-1">
              {goal.skills_required.slice(0, 4).map((skill, idx) => (
                <span key={idx} className="text-xs bg-gray-50 dark:bg-gray-900 text-gray-600 dark:text-gray-300 px-2 py-0.5 rounded">
                  {skill}
                </span>
              ))}
              {goal.skills_required.length > 4 && (
                <span className="text-xs text-gray-400">+{goal.skills_required.length - 4} {t('careerPaths.more')}</span>
              )}
            </div>
          </div>

          {/* Salary */}
          <div className="pt-4 border-t border-gray-100 flex items-center justify-between">
            <span className="text-sm text-gray-500 dark:text-gray-400">{t('careerPaths.salaryRange')}</span>
            <span className="font-semibold text-teal-700">{goal.salary_range}</span>
          </div>
        </div>
      </div>
    </Link>
  );
}

export default function CareerPaths() {
  const { t } = useTranslation();
  const [searchParams, setSearchParams] = useSearchParams();
  const difficulty = searchParams.get('difficulty') || '';

  const { data, isLoading, isError, refetch } = useQuery({
    queryKey: ['career-goals'],
    queryFn: () => careersApi.fetchGoals(),
  });

  // The API may return a plain array or a paginated {results: []} object.
  const raw: unknown = data?.data;
  const goals: CareerGoal[] = Array.isArray(raw)
    ? raw
    : Array.isArray((raw as { results?: unknown } | undefined)?.results)
      ? (raw as { results: CareerGoal[] }).results
      : [];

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
        title={t('careerPaths.title')}
        description={t('careerPaths.seoDescription')}
        url="/careers"
      />
      {/* Header */}
      <div className="mb-8">
        <h1 className="text-3xl font-bold text-gray-900 dark:text-white mb-2">{t('careerPaths.title')}</h1>
        <p className="text-gray-600 dark:text-gray-300">{t('careerPaths.subtitle')}</p>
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
          {t('careerPaths.all')}
        </button>
        {['beginner', 'intermediate', 'advanced'].map(d => (
          <button
            key={d}
            onClick={() => updateFilter('difficulty', difficulty === d ? '' : d)}
            className={`px-4 py-2 rounded-lg text-sm font-medium transition ${
              difficulty === d
                ? 'bg-teal-600 text-white'
                : 'bg-gray-100 dark:bg-gray-800 text-gray-700 dark:text-gray-200 hover:bg-gray-200'
            }`}
          >
            {t(`careerPaths.difficulty.${d}`)}
          </button>
        ))}
      </div>

      {/* Results count */}
      <p className="text-sm text-gray-500 dark:text-gray-400 mb-6">
        {t('careerPaths.showing', { count: filteredGoals.length })}
      </p>

      {/* Grid */}
      {isLoading ? (
        <SkeletonGrid count={6} CardComponent={CareerCardSkeleton} />
      ) : isError && !data ? (
        <QueryErrorState onRetry={refetch} testId="careers-error" />
      ) : filteredGoals.length === 0 ? (
        <div className="text-center py-16">
          <p className="text-gray-500 dark:text-gray-400 text-lg">{t('careerPaths.noResults')}</p>
          <p className="text-gray-400 text-sm mt-2">{t('careerPaths.adjustFilters')}</p>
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