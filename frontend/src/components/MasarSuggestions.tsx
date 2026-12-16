import { useQuery } from '@tanstack/react-query';
import { Link } from 'react-router-dom';
import { useAuth } from '@/contexts/AuthContext';
import { aiCoachApi, CourseSuggestion } from '@/api';
import { useTranslation } from 'react-i18next';
import { Sparkles, ArrowRight } from 'lucide-react';
import { MasarCharacterFull } from '@/components/MasarCharacterFull';
import { useSaveData } from '@/lib/dataSaver';

export default function MasarSuggestions() {
  const { t, i18n } = useTranslation();
  const { isAuthenticated } = useAuth();
  const isArabic = i18n.language === 'ar';
  const saveData = useSaveData();

  const { data: suggestions, isLoading, error } = useQuery({
    queryKey: ['masar-suggestions'],
    queryFn: () => aiCoachApi.getSuggestions(),
    enabled: isAuthenticated,
    retry: 1,
  });

  const items: CourseSuggestion[] = suggestions?.data || [];

  // Don't render anything if not authenticated
  if (!isAuthenticated) return null;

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

  // Show empty state with CTA if no suggestions
  if (items.length === 0 || error) {
    return (
      <div className="bg-gradient-to-br from-teal-50 to-cyan-50 dark:from-teal-900/20 dark:to-cyan-900/20 rounded-xl p-6 shadow-sm border-2 border-teal-200 dark:border-teal-800 relative overflow-hidden">
        {/* Background decoration */}
        <div className="absolute top-0 end-0 opacity-10 pointer-events-none">
          <Sparkles className="w-32 h-32 text-teal-600" />
        </div>

        <div className="flex items-center gap-6 relative z-10">
          {/* WT-22: Save data skips the heavy character art and its wrapper; the text and link stay. */}
          {!saveData && (
            <div className="flex-shrink-0">
              <MasarCharacterFull
                size={100}
                expression="encouraging"
                pose="pointing"
                animated={true}
              />
            </div>
          )}
          <div className="flex-1">
            <h2 className="text-xl font-bold mb-2 text-gray-900 dark:text-white">
              {isArabic ? 'اختيارات مسار لك ✨' : 'Masar Suggestions ✨'}
            </h2>
            <p className="text-sm text-gray-600 dark:text-gray-300 mb-4 leading-relaxed">
              {isArabic
                ? 'دعني أساعدك في اختيار الدورات المناسبة! تحدث معي لأنشئ مسار تعليمي مخصص لك بناءً على أهدافك ومستواك.'
                : "Let me help you find the perfect courses! Chat with me to create a personalized learning path based on your goals and level."}
            </p>
            <Link
              to="/ai-coach"
              className="inline-flex items-center gap-2 px-5 py-2.5 bg-teal-600 hover:bg-teal-700 text-white rounded-lg transition-colors font-semibold text-sm shadow-md hover:shadow-lg"
            >
              {isArabic ? 'تحدث مع مسار' : 'Talk to Masar'}
              <ArrowRight className="w-4 h-4" />
            </Link>
          </div>
        </div>
      </div>
    );
  }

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
              {course.thumbnail && !saveData ? (
                <img src={course.thumbnail} alt="" className="w-full h-full object-cover" />
              ) : course.thumbnail ? (
                // WT-22: save data swapped the picture for the letter; hide it so the link name is unchanged.
                <span aria-hidden="true">{course.title.charAt(0)}</span>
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