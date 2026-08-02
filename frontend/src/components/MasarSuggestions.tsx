import { useQuery } from '@tanstack/react-query';
import { Link } from 'react-router-dom';
import { useAuth } from '@/contexts/AuthContext';
import { aiCoachApi, CourseSuggestion } from '@/api';
import { useTranslation } from 'react-i18next';

export default function MasarSuggestions() {
  const { t, i18n } = useTranslation();
  const { isAuthenticated } = useAuth();
  const isArabic = i18n.language === 'ar';

  const { data: suggestions, isLoading, error } = useQuery({
    queryKey: ['masar-suggestions'],
    queryFn: () => aiCoachApi.getSuggestions(),
    enabled: isAuthenticated,
    retry: 1,
  });

  const items: CourseSuggestion[] = suggestions?.data || [];

  // Don't render anything if not authenticated or if there's an error
  if (!isAuthenticated || error) return null;

  if (isLoading) {
    return (
      <div className="bg-white dark:bg-gray-800 rounded-xl p-6 shadow-sm">
        <h2 className="text-lg font-semibold mb-4 flex items-center gap-2 text-gray-900 dark:text-white">
          <span>✨</span> {t('suggestions.title')}
        </h2>
        <div className="grid gap-4 md:grid-cols-3">
          {[1, 2, 3].map(i => (
            <div key={i} className="h-32 bg-gray-100 dark:bg-gray-700 rounded-lg animate-pulse" />
          ))}
        </div>
      </div>
    );
  }

  // Don't show section if no suggestions
  if (items.length === 0) return null;

  return (
    <div className="bg-white dark:bg-gray-800 rounded-xl p-6 shadow-sm">
      <h2 className="text-lg font-semibold mb-4 flex items-center gap-2 text-gray-900 dark:text-white">
        <span>✨</span> {t('suggestions.title')}
      </h2>
      <div className="grid gap-4 md:grid-cols-3">
        {items.map(course => (
          <Link
            key={course.id}
            to={`/courses/${course.slug}`}
            className="group block bg-gray-50 dark:bg-gray-700 rounded-lg overflow-hidden hover:shadow-md transition"
          >
            <div className="aspect-video bg-gradient-to-br from-teal-600 to-teal-800 flex items-center justify-center text-white/60 text-2xl font-bold">
              {course.thumbnail ? (
                <img src={course.thumbnail} alt="" className="w-full h-full object-cover" />
              ) : (
                course.title.charAt(0)
              )}
            </div>
            <div className="p-3">
              <h3 className="font-medium text-gray-900 dark:text-white line-clamp-1 group-hover:text-teal-600">
                {isArabic && course.title_ar ? course.title_ar : course.title}
              </h3>
              <p className="text-xs text-gray-500 dark:text-gray-400 mt-1 line-clamp-2">
                {isArabic && course.reason_ar ? course.reason_ar : course.reason}
              </p>
            </div>
          </Link>
        ))}
      </div>
    </div>
  );
}