import { useId } from 'react';
import { Link } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import { CoursePrice } from '@/components/CoursePrice';
import type { CourseListItem } from '@/api';

const gradients = [
  'from-teal-600 to-teal-800',
  'from-indigo-600 to-indigo-800',
  'from-emerald-600 to-emerald-800',
  'from-violet-600 to-violet-800',
  'from-amber-500 to-orange-600',
  'from-blue-600 to-blue-800',
  'from-rose-500 to-rose-700',
  'from-cyan-600 to-teal-700',
];
const patterns = ['thumbnail-pattern-dots', 'thumbnail-pattern-waves', 'thumbnail-pattern-geo'];
const levelClass: Record<string, string> = {
  beginner: 'badge-beginner',
  intermediate: 'badge-intermediate',
  advanced: 'badge-advanced',
};

function hashOf(s: string) {
  return s.split('').reduce((a, c) => a + c.charCodeAt(0), 0);
}

function imageProps(c: CourseListItem) {
  if (c.thumbnail_srcset?.srcset) {
    return {
      srcSet: c.thumbnail_srcset.srcset,
      sizes: c.thumbnail_srcset.sizes,
      src: c.thumbnail_webp || c.thumbnail || '',
    };
  }
  const src = c.thumbnail_webp || c.thumbnail;
  return src ? { src } : null;
}

interface CourseCardProps {
  course: CourseListItem;
  /** Extra classes for the link (e.g. fixed width in a scroller). */
  className?: string;
}

/** The ONE course card. The whole card is a single link named by the course title. */
export default function CourseCard({ course, className = '' }: CourseCardProps) {
  const { t, i18n } = useTranslation();
  const uid = useId();
  const titleId = `${uid}-title`;
  const metaId = `${uid}-meta`;
  const levelId = `${uid}-level`;
  const priceId = `${uid}-price`;
  const progressId = `${uid}-progress`;
  const nf = new Intl.NumberFormat(i18n.language === 'ar' ? 'ar-EG' : 'en-US', { maximumFractionDigits: 1 });

  const img = imageProps(course);
  const rating = Number(course.average_rating);
  const hasRating = Number.isFinite(rating) && rating > 0;
  const outcomes = (Array.isArray(course.learning_outcomes) ? course.learning_outcomes : [])
    .filter((o): o is string => typeof o === 'string' && o.trim() !== '')
    .slice(0, 3);
  const progress = course.user_progress
    ? Math.min(100, Math.max(0, Math.round(course.user_progress.progress_percentage)))
    : null;
  const hash = hashOf(course.title);

  return (
    <Link
      to={`/courses/${course.slug}`}
      aria-labelledby={titleId}
      aria-describedby={[levelId, metaId, priceId, progress !== null ? progressId : null].filter(Boolean).join(' ')}
      className={`group block h-full focus-ring rounded-xl ${className}`}
    >
      <div className="h-full bg-card rounded-xl border border-border/60 dark:border-white/8 overflow-hidden shadow-sm hover:shadow-2xl hover:shadow-primary/10 transition-all duration-300 ease-out">
        <div className="relative aspect-[16/10] overflow-hidden">
          {img ? (
            <img
              {...img}
              alt=""
              className="w-full h-full object-cover transition-transform duration-500 group-hover:scale-105"
              loading="lazy"
              decoding="async"
            />
          ) : (
            <div
              aria-hidden="true"
              className={`w-full h-full bg-gradient-to-br ${gradients[hash % gradients.length]} ${patterns[Math.floor(hash / 3) % patterns.length]} flex items-center justify-center transition-transform duration-500 group-hover:scale-105`}
            >
              <span className="text-white/20 text-7xl font-bold select-none">{course.title.charAt(0)}</span>
            </div>
          )}
          <div className="absolute inset-0 bg-gradient-to-t from-black/40 via-transparent to-transparent" />
          {course.is_featured && (
            <span className="absolute top-3 start-3 bg-amber-400/90 text-amber-900 text-[10px] rtl:text-xs font-bold uppercase tracking-wider rtl:tracking-normal px-2.5 py-1 rounded-md">
              {t('courses.featured')}
            </span>
          )}
          <span
            id={levelId}
            data-testid="course-level"
            className={`absolute bottom-3 start-3 text-[10px] rtl:text-xs font-bold uppercase tracking-wider rtl:tracking-normal px-2.5 py-1 rounded-md ${levelClass[course.difficulty] || 'badge-beginner'}`}
          >
            {t(`courses.${course.difficulty}`)}
          </span>
        </div>

        <div className="p-5">
          <p className="text-[10px] rtl:text-xs font-bold uppercase tracking-widest rtl:tracking-normal text-primary mb-2">{course.category_name}</p>
          <h3
            id={titleId}
            className="text-base font-semibold leading-tight text-card-foreground line-clamp-2 mb-2 group-hover:text-primary transition-colors duration-200"
          >
            {course.title}
          </h3>
          {course.instructor_name && (
            <p className="text-sm font-medium text-muted-foreground mb-2">
              <span className="sr-only">{t('courseCard.instructor', { name: course.instructor_name })}</span>
              <span aria-hidden="true">{course.instructor_name}</span>
            </p>
          )}

          <div id={metaId}>
            <div className="flex flex-wrap items-center gap-x-3 gap-y-1 text-xs font-medium text-muted-foreground mb-2">
              <span>{t('courseCard.hours', { hours: nf.format(course.duration_hours) })}</span>
              <span>
                {nf.format(course.total_cards)} {t('courses.cards')}
              </span>
              {hasRating && (
                <span>
                  <span aria-hidden="true">★ {nf.format(rating)}</span>
                  <span className="sr-only">{t('courseCard.rating', { value: nf.format(rating) })}</span>
                </span>
              )}
            </div>

            {outcomes.length > 0 && (
              <div className="mb-2">
                <p className="sr-only">{t('courseCard.outcomes')}</p>
                <ul className="space-y-0.5 text-xs text-muted-foreground list-disc ps-4">
                  {outcomes.map((o, i) => (
                    <li key={i} className="line-clamp-1">
                      {o}
                    </li>
                  ))}
                </ul>
              </div>
            )}
          </div>

          <div id={priceId} className="pt-3 border-t border-border/50 mt-3">
            <CoursePrice
              course={course}
              className="text-lg font-bold text-primary"
              freeClassName="text-lg font-bold text-success"
            />
          </div>

          {progress !== null && (
            <div id={progressId} className="mt-3">
              <div className="flex justify-between text-[10px] rtl:text-xs font-medium text-muted-foreground mb-1">
                <span>{t('courseCard.progressLabel')}</span>
                <span>{t('courseCard.progress', { percent: nf.format(progress) })}</span>
              </div>
              <div
                role="progressbar"
                aria-label={t('courseCard.progressLabel')}
                aria-valuemin={0}
                aria-valuemax={100}
                aria-valuenow={progress}
                className="h-2.5 bg-muted rounded-full overflow-hidden"
              >
                <div className="h-full rounded-full progress-gradient" style={{ width: `${progress}%` }} />
              </div>
            </div>
          )}
        </div>
      </div>
    </Link>
  );
}
