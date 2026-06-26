import { useParams, useNavigate, Link } from "react-router-dom";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import {
  coursesApi,
  reviewsApi,
  CourseDetail as CourseDetailType,
  CardType,
  Review,
} from "@/api";
import { useAuth } from "@/contexts/AuthContext";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { Label } from "@/components/ui/label";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { useState } from "react";
import { DetailSkeleton } from "@/components/LoadingSpinner";
import { ErrorMessage } from "@/components/ErrorBoundary";
import { reviewSchema, ReviewFormData } from "@/lib/validations";
import { CheckCircle, Star } from "lucide-react";

const cardTypeColors: Record<string, string> = {
  knowledge: "bg-red-500",
  quiz: "bg-blue-500",
  action: "bg-emerald-500",
  discussion: "bg-amber-400",
  power: "bg-gray-800",
};

const diffBadge: Record<string, string> = {
  beginner: "bg-green-100 text-green-800",
  intermediate: "bg-blue-100 text-blue-800",
  advanced: "bg-red-100 text-red-800",
};

export default function CourseDetail() {
  const { slug } = useParams<{ slug: string }>();
  const { isAuthenticated } = useAuth();
  const navigate = useNavigate();
  const queryClient = useQueryClient();
  const [enrollError, setEnrollError] = useState("");

  const { data, isLoading, error, refetch } = useQuery({
    queryKey: ["course", slug],
    queryFn: () => coursesApi.fetchBySlug(slug!),
    enabled: !!slug,
  });

  const enrollMutation = useMutation({
    mutationFn: () => coursesApi.enroll(slug!),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["course", slug] });
    },
    onError: (err: unknown) => {
      const error = err as {
        response?: { status?: number; data?: { detail?: string } };
      };
      if (error.response?.status === 409) setEnrollError("Already enrolled!");
      else if (error.response?.status === 401)
        navigate(`/login?redirect=/courses/${slug}`);
      else setEnrollError(error.response?.data?.detail || "Enrollment failed.");
    },
  });

  if (isLoading) return <DetailSkeleton />;

  if (error || !data?.data)
    return (
      <div className="container mx-auto px-4 py-16">
        <ErrorMessage
          title="Course Not Found"
          message="We couldn't find the course you're looking for. It may have been removed or the link is incorrect."
          onRetry={() => refetch()}
          retryText="Try Again"
        />
        <div className="text-center mt-4">
          <Link to="/courses" className="text-teal-600 hover:underline">
            Browse all courses
          </Link>
        </div>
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
            <Link to="/" className="hover:text-white">
              Home
            </Link>
            <span>/</span>
            <Link to="/courses" className="hover:text-white">
              Courses
            </Link>
            <span>/</span>
            <span className="text-white">{course.category_name}</span>
          </div>
          <div className="flex flex-col lg:flex-row gap-8">
            <div className="flex-1">
              <Badge className={`${diffBadge[course.difficulty]} mb-3`}>
                {course.difficulty}
              </Badge>
              <h1 className="text-3xl md:text-4xl font-bold mb-3">
                {course.title}
              </h1>
              {course.subtitle && (
                <p className="text-lg text-teal-200 mb-4">{course.subtitle}</p>
              )}
              <p className="text-teal-100 mb-6">{course.instructor_name}</p>
              <div className="flex flex-wrap gap-4 text-sm text-teal-200">
                <span>⏱ {course.duration_hours} hours</span>
                <span>🃏 {course.total_cards} cards</span>
                <span>🏆 {course.total_points} points</span>
                <span>👥 {course.enrollment_count} enrolled</span>
                {course.reviews_summary.count > 0 && (
                  <span>
                    ⭐ {course.reviews_summary.average} (
                    {course.reviews_summary.count} reviews)
                  </span>
                )}
              </div>
            </div>

            {/* Sidebar card */}
            <div className="lg:w-80 shrink-0">
              <div className="bg-white rounded-xl p-6 text-gray-900 shadow-lg">
                <div className="text-3xl font-bold text-teal-700 mb-4">
                  {course.pricing_type === "free" ? "FREE" : `$${course.price}`}
                </div>
                {enrollError && (
                  <p className="text-red-600 text-sm mb-3">{enrollError}</p>
                )}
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
                      if (!isAuthenticated)
                        navigate(`/login?redirect=/courses/${slug}`);
                      else enrollMutation.mutate();
                    }}
                    disabled={enrollMutation.isPending}
                  >
                    {enrollMutation.isPending ? "Enrolling..." : "Enroll Now"}
                  </Button>
                )}
                {course.user_progress && (
                  <div className="mt-4">
                    <div className="flex justify-between text-sm text-gray-600 mb-1">
                      <span>Progress</span>
                      <span>
                        {Math.round(course.user_progress.progress_percentage)}%
                      </span>
                    </div>
                    <div className="h-2 bg-gray-200 rounded-full overflow-hidden">
                      <div
                        className="h-full bg-teal-500 rounded-full"
                        style={{
                          width: `${course.user_progress.progress_percentage}%`,
                        }}
                      />
                    </div>
                    <p className="text-xs text-gray-500 mt-2">
                      {course.user_progress.cards_revealed} cards ·{" "}
                      {course.user_progress.points_earned} pts
                    </p>
                  </div>
                )}
                <div className="mt-4 pt-4 border-t space-y-2 text-sm text-gray-600">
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
                <h2 className="text-xl font-bold text-gray-900 mb-4">
                  About This Course
                </h2>
                <p className="text-gray-700 whitespace-pre-line">
                  {course.description}
                </p>
              </div>
              {course.learning_outcomes.length > 0 && (
                <div>
                  <h2 className="text-xl font-bold text-gray-900 mb-4">
                    What You'll Learn
                  </h2>
                  <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
                    {course.learning_outcomes.map((o, i) => (
                      <div key={i} className="flex gap-2">
                        <span className="text-teal-600 mt-0.5">✓</span>
                        <span className="text-gray-700 text-sm">{o}</span>
                      </div>
                    ))}
                  </div>
                </div>
              )}
              {course.prerequisites && (
                <div>
                  <h2 className="text-xl font-bold text-gray-900 mb-3">
                    Prerequisites
                  </h2>
                  <p className="text-gray-700">{course.prerequisites}</p>
                </div>
              )}
            </div>
          </TabsContent>

          <TabsContent value="curriculum">
            <div className="max-w-3xl">
              <h2 className="text-xl font-bold text-gray-900 mb-4">
                Card Breakdown
              </h2>
              <div className="grid grid-cols-2 md:grid-cols-5 gap-3 mb-8">
                {Object.entries(course.card_breakdown).map(([type, count]) => (
                  <div
                    key={type}
                    className="bg-white rounded-lg border p-3 text-center"
                  >
                    <div
                      className={`w-3 h-3 rounded-full ${cardTypeColors[type]} mx-auto mb-2`}
                    />
                    <p className="text-sm font-medium capitalize">{type}</p>
                    <p className="text-2xl font-bold text-gray-900">{count}</p>
                  </div>
                ))}
              </div>
              {course.preview_cards.length > 0 && (
                <div>
                  <h3 className="font-semibold text-gray-700 mb-3">
                    Preview Cards
                  </h3>
                  <div className="space-y-3">
                    {course.preview_cards.map((card: CardType) => (
                      <div key={card.id} className="border rounded-lg p-4">
                        <div className="flex items-center gap-2 mb-2">
                          <span
                            className={`w-2 h-2 rounded-full ${cardTypeColors[card.card_type]}`}
                          />
                          <span className="text-xs font-medium text-gray-500 uppercase">
                            {card.card_type}
                          </span>
                          <span className="text-xs text-gray-400 ml-auto">
                            {card.points} pts
                          </span>
                        </div>
                        <h4 className="font-semibold text-gray-900">
                          {card.title}
                        </h4>
                        <p className="text-sm text-gray-600 mt-1">
                          {card.content}
                        </p>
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

/** Reviews summary type from API */
interface ReviewsSummary {
  count: number;
  average: number;
  distribution: Record<string, number>;
}

function ReviewsSection({
  slug,
  summary,
}: {
  slug: string;
  summary: ReviewsSummary;
}) {
  const queryClient = useQueryClient();
  const { isAuthenticated } = useAuth();
  const [showReviewForm, setShowReviewForm] = useState(false);
  const [reviewSuccess, setReviewSuccess] = useState(false);

  const { data, isLoading } = useQuery({
    queryKey: ["reviews", slug],
    queryFn: () => coursesApi.fetchReviews(slug),
  });

  const {
    register,
    handleSubmit,
    formState: { errors, isSubmitting, isValid },
    watch,
    reset,
    setValue,
  } = useForm<ReviewFormData>({
    resolver: zodResolver(reviewSchema),
    mode: "onChange",
    defaultValues: {
      rating: 0,
      review_text: "",
    },
  });

  const selectedRating = watch("rating");

  // Get course ID from the course data
  const { data: courseData } = useQuery({
    queryKey: ["course", slug],
    queryFn: () => coursesApi.fetchBySlug(slug),
    enabled: showReviewForm,
  });

  const reviewMutation = useMutation({
    mutationFn: (data: ReviewFormData) => {
      const courseId = courseData?.data?.id;
      if (!courseId) throw new Error("Course not found");
      return reviewsApi.create({
        course: courseId,
        rating: data.rating,
        review_text: data.review_text || "",
      });
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["reviews", slug] });
      queryClient.invalidateQueries({ queryKey: ["course", slug] });
      setReviewSuccess(true);
      setShowReviewForm(false);
      reset();
      setTimeout(() => setReviewSuccess(false), 3000);
    },
  });

  const onSubmitReview = (data: ReviewFormData) => {
    reviewMutation.mutate(data);
  };

  const reviews = data?.data?.results || [];

  return (
    <div className="max-w-3xl">
      <div className="flex items-center justify-between mb-6">
        <div className="flex items-center gap-4">
          <div className="text-4xl font-bold text-gray-900">
            {summary.average}
          </div>
          <div>
            <div className="text-yellow-400 text-lg">
              {"⭐".repeat(Math.round(summary.average))}
            </div>
            <p className="text-sm text-gray-500">{summary.count} reviews</p>
          </div>
        </div>
        {isAuthenticated && !showReviewForm && (
          <Button
            onClick={() => setShowReviewForm(true)}
            variant="outline"
            className="text-teal-700 border-teal-700 hover:bg-teal-50"
          >
            Write a Review
          </Button>
        )}
      </div>

      {reviewSuccess && (
        <div
          className="bg-green-50 text-green-700 text-sm rounded-lg p-3 mb-4 flex items-center gap-2"
          role="alert"
        >
          <CheckCircle className="w-4 h-4" />
          Review submitted successfully!
        </div>
      )}

      {/* Review Form */}
      {showReviewForm && (
        <div className="bg-gray-50 rounded-xl p-6 mb-6">
          <div className="flex items-center justify-between mb-4">
            <h3 className="text-lg font-semibold text-gray-900">
              Write a Review
            </h3>
            <button
              onClick={() => {
                setShowReviewForm(false);
                reset();
              }}
              className="text-gray-500 hover:text-gray-700"
              aria-label="Close review form"
            >
              ✕
            </button>
          </div>

          <form onSubmit={handleSubmit(onSubmitReview)} className="space-y-4">
            {/* Star Rating */}
            <div>
              <Label className="text-sm font-medium text-gray-700 mb-2 block">
                Rating
              </Label>
              <div className="flex gap-1">
                {[1, 2, 3, 4, 5].map((star) => (
                  <button
                    key={star}
                    type="button"
                    onClick={() =>
                      setValue("rating", star, { shouldValidate: true })
                    }
                    className={`p-1 transition-colors ${
                      star <= selectedRating
                        ? "text-yellow-400"
                        : "text-gray-300"
                    } hover:text-yellow-500`}
                    aria-label={`Rate ${star} star${star > 1 ? "s" : ""}`}
                  >
                    <Star className="w-8 h-8 fill-current" />
                  </button>
                ))}
              </div>
              <input
                type="hidden"
                {...register("rating", { valueAsNumber: true })}
                value={selectedRating}
              />
              {errors.rating && (
                <p className="text-sm text-red-600 mt-1" role="alert">
                  {errors.rating.message}
                </p>
              )}
            </div>

            {/* Review Text */}
            <div>
              <Label
                htmlFor="review_text"
                className="text-sm font-medium text-gray-700 mb-2 block"
              >
                Review (optional)
              </Label>
              <textarea
                id="review_text"
                {...register("review_text")}
                rows={4}
                className={`w-full border rounded-lg p-3 text-sm focus:outline-none focus:ring-2 focus:ring-teal-500 ${
                  errors.review_text ? "border-red-500" : "border-gray-300"
                }`}
                placeholder="Share your experience with this course..."
                aria-invalid={errors.review_text ? "true" : "false"}
                aria-describedby={
                  errors.review_text ? "review_text-error" : undefined
                }
              />
              {errors.review_text && (
                <p
                  id="review_text-error"
                  className="text-sm text-red-600 mt-1"
                  role="alert"
                >
                  {errors.review_text.message}
                </p>
              )}
              <p className="text-xs text-gray-500 mt-1">
                {watch("review_text")?.length || 0}/1000 characters
              </p>
            </div>

            {/* Submit Button */}
            <div className="flex gap-3">
              <Button
                type="submit"
                className="bg-teal-700 hover:bg-teal-800"
                disabled={isSubmitting || !isValid || selectedRating === 0}
              >
                {isSubmitting ? "Submitting..." : "Submit Review"}
              </Button>
              <Button
                type="button"
                variant="outline"
                onClick={() => {
                  setShowReviewForm(false);
                  reset();
                }}
              >
                Cancel
              </Button>
            </div>

            {reviewMutation.isError && (
              <p className="text-sm text-red-600" role="alert">
                {(
                  reviewMutation.error as {
                    response?: { data?: { detail?: string } };
                  }
                )?.response?.data?.detail ||
                  "Failed to submit review. Please try again."}
              </p>
            )}
          </form>
        </div>
      )}

      {/* Reviews List */}
      {isLoading ? (
        <div className="space-y-4">
          {Array.from({ length: 3 }).map((_, i) => (
            <div key={i} className="border rounded-lg p-4 animate-pulse">
              <div className="flex items-center justify-between mb-2">
                <div className="h-4 bg-gray-200 rounded w-24" />
                <div className="h-4 bg-gray-200 rounded w-20" />
              </div>
              <div className="h-4 bg-gray-200 rounded w-full" />
            </div>
          ))}
        </div>
      ) : reviews.length === 0 ? (
        <div className="text-center py-8 bg-gray-50 rounded-xl">
          <p className="text-gray-500">No reviews yet.</p>
          {isAuthenticated && !showReviewForm && (
            <Button
              onClick={() => setShowReviewForm(true)}
              variant="link"
              className="text-teal-700 mt-2"
            >
              Be the first to review!
            </Button>
          )}
        </div>
      ) : (
        <div className="space-y-4">
          {reviews.map((r: Review) => (
            <div key={r.id} className="border rounded-lg p-4">
              <div className="flex items-center justify-between mb-2">
                <span className="font-medium text-gray-900">{r.user_name}</span>
                <span className="text-yellow-400">{"⭐".repeat(r.rating)}</span>
              </div>
              {r.review_text && (
                <p className="text-sm text-gray-700">{r.review_text}</p>
              )}
              {r.created_at && (
                <p className="text-xs text-gray-400 mt-2">
                  {new Date(r.created_at).toLocaleDateString()}
                </p>
              )}
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
