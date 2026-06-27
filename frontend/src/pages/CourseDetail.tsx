import { useParams, useNavigate, Link } from 'react-router-dom';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { coursesApi, CourseDetail as CourseDetailType, CardType } from '@/api';
import { useAuth } from '@/contexts/AuthContext';
import { Button } from '@/components/ui/button';
import { Badge } from '@/components/ui/badge';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs';
import { useState } from 'react';

const cardTypeColors: Record<string, string> = {
  knowledge: 'bg-red-500',
  quiz: 'bg-blue-500',
  action: 'bg-emerald-500',
  discussion: 'bg-amber-400',
  power: 'bg-gray-800',
};

const diffBadge: Record<string, string> = {
  beginner: 'bg-green-100 text-green-800',
  intermediate: 'bg-blue-100 text-blue-800',
  advanced: 'bg-red-100 text-red-800',
};

export default function CourseDetail() {
  const { slug } = useParams<{ slug: string }>();
  const { isAuthenticated } = useAuth();
  const navigate = useNavigate();
  const queryClient = useQueryClient();
  const [enrollError, setEnrollError] = useState('');

  const { data, isLoading, error } = useQuery({
    queryKey: ['course', slug],
    queryFn: () => coursesApi.fetchBySlug(slug!),
    enabled: !!slug,
  });

  const enrollMutation = useMutation({
    mutationFn: () => coursesApi.enroll(slug!),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['course', slug] });
    },
    onError: (err: any) => {
      if (err.response?.status === 409) setEnrollError('Already enrolled!');
      else if (err.response?.status === 401) navigate(`/login?redirect=/courses/${slug}`);
      else setEnrollError(err.response?.data?.detail || 'Enrollment failed.');
    },
  });

  if (isLoading) return (
    <div className="container mx-auto px-4 py-12">
      <div className="animate-pulse space-y-4">
        <div className="h-8 bg-gray-200 rounded w-2/3" />
        <div className="h-4 bg-gray-200 rounded w-1/3" />
        <div className="h-64 bg-gray-100 dark:bg-gray-800 rounded-xl mt-8" />
      </div>
    </div>
  );

  if (error || !data?.data) return (
    <div className="container mx-auto px-4 py-16 text-center">
      <p className="text-gray-500 dark:text-gray-400 text-lg">Course not found</p>
      <Link to="/courses" className="text-teal-600 hover:underline mt-4 inline-block">Browse courses</Link>
    </div>
  );

  const course: CourseDetailType = data.data;
  const isEnrolled = course.is_enrolled;

  return (
    <div>
      {/* Hero header */}
      <div className="bg-gradient-to-br from-teal-800 to-teal-900 text-white">
        <div className="container mx-auto px-4 py-12">
          <div className="flex items-center gap-2 text-sm text-teal-200 mb-4">
            <Link to="/" className="hover:text-white">Home</Link>
            <span>/</span>
            <Link to="/courses" className="hover:text-white">Courses</Link>
            <span>/</span>
            <span className="text-white">{course.category_name}</span>
          </div>
          <div className="flex flex-col lg:flex-row gap-8">
            <div className="flex-1">
              <Badge className={`${diffBadge[course.difficulty]} mb-3`}>{course.difficulty}</Badge>
              <h1 className="text-3xl md:text-4xl font-bold mb-3">{course.title}</h1>
              {course.subtitle && <p className="text-lg text-teal-200 mb-4">{course.subtitle}</p>}
              <p className="text-teal-100 mb-6">{course.instructor_name}</p>
              <div className="flex flex-wrap gap-4 text-sm text-teal-200">
                <span>⏱ {course.duration_hours} hours</span>
                <span>🃏 {course.total_cards} cards</span>
                <span>🏆 {course.total_points} points</span>
                <span>👥 {course.enrollment_count} enrolled</span>
                {course.reviews_summary.count > 0 && (
                  <span>⭐ {course.reviews_summary.average} ({course.reviews_summary.count} reviews)</span>
                )}
              </div>
            </div>

            {/* Sidebar card */}
            <div className="lg:w-80 shrink-0">
              <div className="bg-white dark:bg-gray-800 rounded-xl p-6 text-gray-900 dark:text-white shadow-lg">
                <div className="text-3xl font-bold text-teal-700 mb-4">
                  {course.pricing_type === 'free' ? 'FREE' : `$${course.price}`}
                </div>
                {enrollError && <p className="text-red-600 text-sm mb-3">{enrollError}</p>}
                {isEnrolled ? (
                  <Button
                    className="w-full bg-teal-700 hover:bg-teal-800"
                    onClick={() => navigate(`/player/${slug}`)}
                  >
                    Continue Learning
                  </Button>
                ) : (
                  <Button
                    className="w-full bg-teal-700 hover:bg-teal-800"
                    onClick={() => {
                      if (!isAuthenticated) navigate(`/login?redirect=/courses/${slug}`);
                      else enrollMutation.mutate();
                    }}
                    disabled={enrollMutation.isPending}
                  >
                    {enrollMutation.isPending ? 'Enrolling...' : 'Enroll Now'}
                  </Button>
                )}
                {course.user_progress && (
                  <div className="mt-4">
                    <div className="flex justify-between text-sm text-gray-600 dark:text-gray-300 mb-1">
                      <span>Progress</span>
                      <span>{Math.round(course.user_progress.progress_percentage)}%</span>
                    </div>
                    <div className="h-2 bg-gray-200 rounded-full overflow-hidden">
                      <div className="h-full bg-teal-500 rounded-full" style={{ width: `${course.user_progress.progress_percentage}%` }} />
                    </div>
                    <p className="text-xs text-gray-500 dark:text-gray-400 mt-2">
                      {course.user_progress.cards_revealed} cards · {course.user_progress.points_earned} pts
                    </p>
                  </div>
                )}
                <div className="mt-4 pt-4 border-t space-y-2 text-sm text-gray-600 dark:text-gray-300 dark:text-gray-300">
                  <p>📚 {course.total_cards} cards</p>
                  <p>⏱ {course.duration_hours} hours</p>
                  <p>📊 {course.difficulty}</p>
                  {course.age_group && <p>👤 Ages {course.age_group}</p>}
                </div>
              </div>
            </div>
          </div>
        </div>
      </div>

      {/* Content tabs */}
      <div className="container mx-auto px-4 py-8">
        <Tabs defaultValue="overview">
          <TabsList className="mb-6">
            <TabsTrigger value="overview">Overview</TabsTrigger>
            <TabsTrigger value="curriculum">Curriculum</TabsTrigger>
            <TabsTrigger value="reviews">Reviews</TabsTrigger>
          </TabsList>

          <TabsContent value="overview">
            <div className="max-w-3xl space-y-8">
              <div>
                <h2 className="text-xl font-bold text-gray-900 dark:text-white mb-4">About This Course</h2>
                <p className="text-gray-700 dark:text-gray-200 whitespace-pre-line">{course.description}</p>
              </div>
              {course.learning_outcomes.length > 0 && (
                <div>
                  <h2 className="text-xl font-bold text-gray-900 dark:text-white mb-4">What You'll Learn</h2>
                  <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
                    {course.learning_outcomes.map((o, i) => (
                      <div key={i} className="flex gap-2">
                        <span className="text-teal-600 mt-0.5">✓</span>
                        <span className="text-gray-700 dark:text-gray-200 text-sm">{o}</span>
                      </div>
                    ))}
                  </div>
                </div>
              )}
              {course.prerequisites && (
                <div>
                  <h2 className="text-xl font-bold text-gray-900 dark:text-white mb-3">Prerequisites</h2>
                  <p className="text-gray-700 dark:text-gray-200 dark:text-gray-200">{course.prerequisites}</p>
                </div>
              )}
            </div>
          </TabsContent>

          <TabsContent value="curriculum">
            <div className="max-w-3xl">
              <h2 className="text-xl font-bold text-gray-900 dark:text-white mb-4">Card Breakdown</h2>
              <div className="grid grid-cols-2 md:grid-cols-5 gap-3 mb-8">
                {Object.entries(course.card_breakdown).map(([type, count]) => (
                  <div key={type} className="bg-white dark:bg-gray-800 rounded-lg border p-3 text-center">
                    <div className={`w-3 h-3 rounded-full ${cardTypeColors[type]} mx-auto mb-2`} />
                    <p className="text-sm font-medium capitalize">{type}</p>
                    <p className="text-2xl font-bold text-gray-900 dark:text-white dark:text-white">{count}</p>
                  </div>
                ))}
              </div>
              {course.preview_cards.length > 0 && (
                <div>
                  <h3 className="font-semibold text-gray-700 dark:text-gray-200 mb-3">Preview Cards</h3>
                  <div className="space-y-3">
                    {course.preview_cards.map((card: CardType) => (
                      <div key={card.id} className="border rounded-lg p-4">
                        <div className="flex items-center gap-2 mb-2">
                          <span className={`w-2 h-2 rounded-full ${cardTypeColors[card.card_type]}`} />
                          <span className="text-xs font-medium text-gray-500 dark:text-gray-400 uppercase">{card.card_type}</span>
                          <span className="text-xs text-gray-400 ml-auto">{card.points} pts</span>
                        </div>
                        <h4 className="font-semibold text-gray-900 dark:text-white dark:text-white">{card.title}</h4>
                        <p className="text-sm text-gray-600 dark:text-gray-300 mt-1">{card.content}</p>
                      </div>
                    ))}
                  </div>
                </div>
              )}
            </div>
          </TabsContent>

          <TabsContent value="reviews">
            <ReviewsSection slug={slug!} summary={course.reviews_summary} />
          </TabsContent>
        </Tabs>
      </div>
    </div>
  );
}

function ReviewsSection({ slug, summary }: { slug: string; summary: any }) {
  const { data } = useQuery({
    queryKey: ['reviews', slug],
    queryFn: () => coursesApi.fetchReviews(slug),
  });

  const reviews = data?.data?.results || [];

  return (
    <div className="max-w-3xl">
      <div className="flex items-center gap-4 mb-6">
        <div className="text-4xl font-bold text-gray-900 dark:text-white dark:text-white">{summary.average}</div>
        <div>
          <div className="text-yellow-400 text-lg">{'⭐'.repeat(Math.round(summary.average))}</div>
          <p className="text-sm text-gray-500 dark:text-gray-400 dark:text-gray-400">{summary.count} reviews</p>
        </div>
      </div>
      {reviews.length === 0 ? (
        <p className="text-gray-500 dark:text-gray-400 dark:text-gray-400">No reviews yet.</p>
      ) : (
        <div className="space-y-4">
          {reviews.map((r: any) => (
            <div key={r.id} className="border rounded-lg p-4">
              <div className="flex items-center justify-between mb-2">
                <span className="font-medium text-gray-900 dark:text-white dark:text-white">{r.user_name}</span>
                <span className="text-yellow-400">{'⭐'.repeat(r.rating)}</span>
              </div>
              {r.review_text && <p className="text-sm text-gray-700 dark:text-gray-200 dark:text-gray-200">{r.review_text}</p>}
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
